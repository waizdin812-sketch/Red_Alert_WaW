import sys
import types
import unittest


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

from launcher_lib.core.mp_network import RoomServer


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


if __name__ == '__main__':
    unittest.main()
