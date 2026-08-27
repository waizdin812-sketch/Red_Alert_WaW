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

from launcher_lib.core.mp_network import RoomBroadcaster, RoomDiscovery, RoomServer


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


class RoomDiscoveryLifecycleTests(unittest.TestCase):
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
