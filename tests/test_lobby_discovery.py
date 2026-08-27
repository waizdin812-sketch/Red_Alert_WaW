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

from launcher_lib.core.lobby_discovery import GameLobbyDiscovery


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


if __name__ == '__main__':
    unittest.main()
