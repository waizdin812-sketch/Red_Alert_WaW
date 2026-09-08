import json
import sys
import types
import unittest
from unittest.mock import MagicMock


if 'PyQt5.QtCore' not in sys.modules:
    qtcore = types.ModuleType('PyQt5.QtCore')

    class QThread:
        def __init__(self, parent=None):
            self.parent = parent

    class Signal:
        def emit(self, *_args):
            pass

    qtcore.QThread = QThread
    qtcore.QTimer = object
    qtcore.pyqtSignal = lambda *_args: Signal()
    pyqt5 = types.ModuleType('PyQt5')
    pyqt5.QtCore = qtcore
    sys.modules['PyQt5'] = pyqt5
    sys.modules['PyQt5.QtCore'] = qtcore

from launcher_lib.core.mp_network import RoomBroadcaster, RoomClient, RoomDiscovery, RoomServer


class RoomAdmissionTests(unittest.TestCase):
    def test_rejects_join_while_game_is_running(self):
        server = RoomServer(max_players=8)

        server.set_game_status('gaming')

        self.assertEqual('房间正在进行中', server.join_rejection_reason('new-player'))

    def test_rejects_join_when_human_and_ai_slots_fill_room(self):
        server = RoomServer(max_players=4)
        server._clients = {'p1': {}, 'p2': {}}
        server._ai_count_callback = lambda: 1

        self.assertEqual('房间已满', server.join_rejection_reason('new-player'))

    def test_player_config_rejects_unknown_or_invalid_values(self):
        self.assertTrue(RoomServer._valid_player_config({
            'country': '随机', 'color': '随机', 'team': 'A', 'position': '8'}))
        self.assertFalse(RoomServer._valid_player_config({'team': '作弊队'}))
        self.assertFalse(RoomServer._valid_player_config({'position': '9'}))
        self.assertFalse(RoomServer._valid_player_config({'unexpected': 'value'}))

    def test_join_identity_requires_current_protocol_and_registered_nickname(self):
        self.assertIsNone(RoomServer._join_request_error({
            'protocol_version': 2,
            'player_id': 'client_' + 'a' * 32,
            'player_name': 'Player_01',
        }))
        self.assertIsNone(RoomServer._join_request_error({
            'protocol_version': 2,
            'player_id': 'client_' + 'b' * 32,
            'player_name': 'Player-01',
        }))
        self.assertIsNone(RoomServer._join_request_error({
            'protocol_version': 2,
            'player_id': 'client_' + 'c' * 32,
            'player_name': 'X',
        }))
        self.assertIn('版本', RoomServer._join_request_error({
            'protocol_version': 1,
            'player_id': 'client_' + 'a' * 32,
            'player_name': 'Player_01',
        }))
        self.assertIn('昵称', RoomServer._join_request_error({
            'protocol_version': 2,
            'player_id': 'client_' + 'a' * 32,
            'player_name': '坏名字',
        }))

    def test_ready_state_must_be_boolean(self):
        self.assertTrue(RoomServer._valid_ready_state(True))
        self.assertFalse(RoomServer._valid_ready_state('true'))

    def test_room_updates_are_blocked_after_start_begins(self):
        server = RoomServer()
        self.assertTrue(server.accepts_room_updates())

        server.set_game_status('gaming')

        self.assertFalse(server.accepts_room_updates())

    def test_ready_player_cannot_update_match_config(self):
        server = RoomServer()
        server._clients = {'p1': {'ready': False}}

        self.assertTrue(server.can_accept_player_config('p1'))
        server._clients['p1']['ready'] = True
        self.assertFalse(server.can_accept_player_config('p1'))
        server._clients['p1']['ready'] = False
        self.assertTrue(server.can_accept_player_config('p1'))


class RoomStartProtocolTests(unittest.TestCase):
    def test_prepare_and_launch_are_separate_messages(self):
        client = RoomClient('10.10.0.1')
        client.game_preparing = MagicMock()
        client.game_launching = MagicMock()

        client._dispatch_message({
            'type': 'game_prepare', 'game_id': 'g1', 'spawn_ini': 'ini',
            'map_directives': {'map_section': 'TEST'},
        })
        client.game_preparing.emit.assert_called_once_with(
            'g1', 'ini', {'map_section': 'TEST'})
        client.game_launching.emit.assert_not_called()

        client._dispatch_message({'type': 'game_launch', 'game_id': 'g1'})
        client.game_launching.emit.assert_called_once_with('g1')

    def test_duplicate_prepare_message_is_ignored(self):
        client = RoomClient('10.10.0.1')
        client.game_preparing = MagicMock()
        message = {'type': 'game_prepare', 'game_id': 'g1', 'spawn_ini': 'ini'}

        client._dispatch_message(message)
        client._dispatch_message(message)

        client.game_preparing.emit.assert_called_once()

    def test_cancel_allows_same_game_to_be_prepared_again(self):
        client = RoomClient('10.10.0.1')
        client.game_preparing = MagicMock()
        client.game_cancelled = MagicMock()
        message = {'type': 'game_prepare', 'game_id': 'g1', 'spawn_ini': 'ini'}

        client._dispatch_message(message)
        client._dispatch_message({'type': 'game_cancel', 'game_id': 'g1', 'reason': '失败'})
        client._dispatch_message(message)

        self.assertEqual(2, client.game_preparing.emit.call_count)
        client.game_cancelled.emit.assert_called_once_with('g1', '失败')


class RoomDiscoveryLifecycleTests(unittest.TestCase):
    def test_stop_closes_socket_to_wake_receive_loop(self):
        discovery = RoomDiscovery()
        discovery._running = True
        discovery._sock = MagicMock()

        discovery.stop()

        self.assertFalse(discovery._running)
        discovery._sock.close.assert_called_once_with()

    def test_room_closed_message_removes_room_immediately(self):
        discovery = RoomDiscovery()
        discovery._rooms['10.10.10.21'] = {
            'info': {'host_ip': '10.10.10.21', 'room_id': 'room-1'},
            'last_seen': 1.0,
        }

        discovery.process_message({
            'type': 'room_closed',
            'data': {'host_ip': '10.10.10.21', 'room_id': 'room-1'},
        }, ('10.10.10.21', 12345))

        self.assertNotIn('10.10.10.21', discovery._rooms)

    def test_room_updates_preserve_room_id(self):
        broadcaster = RoomBroadcaster({
            'room_id': 'room-1',
            'host_ip': '10.10.10.21',
            'room_name': '旧名称',
        })

        broadcaster.update_room_info({'room_name': '新名称'})

        self.assertEqual('room-1', broadcaster.room_info['room_id'])

    def test_stopping_broadcaster_sends_room_closed_message(self):
        broadcaster = RoomBroadcaster({
            'room_id': 'room-1',
            'host_ip': '10.10.10.21',
        }, broadcast_addr='10.10.10.255')
        broadcaster._sock = MagicMock()

        broadcaster.stop()

        payload, destination = broadcaster._sock.sendto.call_args.args
        self.assertEqual('room_closed', json.loads(payload.decode('utf-8'))['type'])
        self.assertEqual(('10.10.10.255', 19850), destination)


if __name__ == '__main__':
    unittest.main()
