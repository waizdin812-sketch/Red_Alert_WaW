import sys
import types
import unittest
from unittest.mock import MagicMock, patch


if 'PyQt5.QtCore' not in sys.modules:
    qtcore = types.ModuleType('PyQt5.QtCore')

    class QThread:
        def __init__(self, parent=None):
            self.parent = parent

    class Signal:
        def emit(self, *_args):
            pass

    qtcore.QThread = QThread
    qtcore.pyqtSignal = lambda *_args: Signal()
    pyqt5 = types.ModuleType('PyQt5')
    pyqt5.QtCore = qtcore
    sys.modules['PyQt5'] = pyqt5
    sys.modules['PyQt5.QtCore'] = qtcore

from launcher_lib.core.lobby_discovery import (
    CMD_ANSWER_PLAYER,
    CommHeader,
    CMD_PLAYER_HERE,
    GameLobbyDiscovery,
    build_packet,
    parse_packet,
)


class GameLobbyDiscoverySocketTests(unittest.TestCase):
    def test_receive_socket_listens_on_all_interfaces(self):
        discovery = GameLobbyDiscovery(my_ip='10.10.10.21')
        receive_socket = MagicMock()
        send_socket = MagicMock()

        def stop_receive(*_args):
            discovery._running = False
            raise OSError()

        receive_socket.recvfrom.side_effect = stop_receive

        with patch('launcher_lib.core.lobby_discovery.socket.socket',
                   side_effect=[receive_socket, send_socket]):
            discovery.run()

        receive_socket.bind.assert_called_once_with(('', 5000))

    def test_send_socket_uses_selected_virtual_ip(self):
        discovery = GameLobbyDiscovery(my_ip='10.10.10.21')
        receive_socket = MagicMock()
        send_socket = MagicMock()

        def stop_receive(*_args):
            discovery._running = False
            raise OSError()

        receive_socket.recvfrom.side_effect = stop_receive

        with patch('launcher_lib.core.lobby_discovery.socket.socket',
                   side_effect=[receive_socket, send_socket]):
            discovery.run()

        send_socket.bind.assert_called_once_with(('10.10.10.21', 0))

    def test_player_heartbeat_gets_direct_reply_on_sender_endpoint(self):
        discovery = GameLobbyDiscovery(
            my_name='CC',
            my_ip='10.10.10.21',
        )
        discovery._send_sock = MagicMock()
        remote_addr = ('10.10.10.22', 43125)

        discovery._process_datagram(
            build_packet(CMD_PLAYER_HERE, 'yy', packet_id=7),
            remote_addr,
        )

        self.assertEqual(discovery._peer_endpoints['10.10.10.22'], remote_addr)
        reply_data, reply_addr = discovery._send_sock.sendto.call_args.args
        _header, reply_packet = parse_packet(reply_data)
        self.assertEqual(reply_addr, remote_addr)
        self.assertEqual(reply_packet.command, CMD_ANSWER_PLAYER)
        self.assertEqual(reply_packet.name, 'CC')

    def test_lobby_chat_is_also_sent_to_known_peer_endpoints(self):
        discovery = GameLobbyDiscovery(
            my_name='CC',
            my_ip='10.10.10.21',
            broadcast_addr='10.10.10.255',
        )
        discovery._send_sock = MagicMock()
        discovery._peer_endpoints = {
            '10.10.10.22': ('10.10.10.22', 43125),
        }

        discovery.send_lobby_chat('hello')

        destinations = [call.args[1] for call in discovery._send_sock.sendto.call_args_list]
        self.assertEqual(
            destinations,
            [('10.10.10.255', 5000), ('10.10.10.22', 43125)],
        )

    def test_duplicate_filter_does_not_suppress_player_heartbeats(self):
        discovery = GameLobbyDiscovery(my_ip='10.10.10.21')
        header = CommHeader()
        header.packet_id = 9

        self.assertFalse(discovery._is_duplicate_packet(
            '10.10.10.22', header, CMD_PLAYER_HERE,
        ))
        self.assertFalse(discovery._is_duplicate_packet(
            '10.10.10.22', header, CMD_PLAYER_HERE,
        ))


if __name__ == '__main__':
    unittest.main()
