import os
import sys
from pathlib import Path
from types import SimpleNamespace

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

from PyQt5 import QtCore, QtWidgets


ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from launcher_lib.ui.kanbanniang_mixin import KanbanniangMixin


class _Host(KanbanniangMixin, QtWidgets.QWidget):
    pass


def test_hover_hint_follows_mouse_without_intercepting_input():
    app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    host = _Host()
    host.resize(500, 400)
    host.kbn_windowset = True
    host.kbn_label = QtWidgets.QLabel(host)
    host.kbn_label.setGeometry(20, 30, 200, 250)
    host._init_kbn_hover_hint()
    host.show()

    event = SimpleNamespace(pos=lambda: QtCore.QPoint(40, 50))
    host._show_kbn_hover_hint(event)
    app.processEvents()

    assert host.kbn_hover_hint.text() == '右键点击打开菜单'
    assert host.kbn_hover_hint.testAttribute(QtCore.Qt.WA_TransparentForMouseEvents)
    assert host.kbn_hover_hint.isVisible()
    assert host.kbn_hover_hint.pos() == QtCore.QPoint(72, 92)
    assert host._kbn_hover_hint_fade.state() == QtCore.QAbstractAnimation.Running
    assert host.kbn_hover_hint.styleSheet().find('color: transparent') >= 0
    assert host.kbn_hover_hint.styleSheet().find('background-color: transparent') >= 0
    assert not host.kbn_hover_hint.windowFlags() & QtCore.Qt.WindowStaysOnTopHint
    assert host._kbn_hover_hint_fade.duration() == 650
    assert host.kbn_hover_hint.testAttribute(QtCore.Qt.WA_TranslucentBackground)
    assert not host.kbn_hover_hint.mask().isNull()

    host.kbn_frame = QtWidgets.QFrame(host)
    right_click = SimpleNamespace(
        button=lambda: QtCore.Qt.RightButton,
        windowPos=lambda: QtCore.QPointF(80, 90),
    )
    host.kanbanniang_start_position(right_click)
    assert not host.kbn_hover_hint.isVisible()
    assert host.kbn_frame.isVisible()
    host.close()


def test_mouse_move_without_a_middle_button_drag_is_ignored():
    app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    host = _Host()

    # Mouse tracking may deliver this before any mousePressEvent.
    event = SimpleNamespace(buttons=lambda: QtCore.Qt.NoButton)
    host.kanbanniang_function(event)

    host.mouse_start_type = QtCore.Qt.MiddleButton
    host.kanbanniang_function(event)
    host.close()


def test_closed_kanbanniang_does_not_show_hover_hint_or_bubble():
    app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    host = _Host()
    host.resize(500, 400)
    host.kbn_windowset = True
    host.kbn_show = 0
    host.tips_show = 1
    host.kbn_label = QtWidgets.QLabel(host)
    host.kbn_label.setGeometry(20, 30, 200, 250)
    host.kbn_label.show()
    host._init_kbn_hover_hint()
    host.kbn_bubble = _BubbleSpy()
    host.kbn_txt_data = ['测试提示']

    event = SimpleNamespace(pos=lambda: QtCore.QPoint(40, 50))
    host._show_kbn_hover_hint(event)
    host._show_bubble()
    host._show_kbn_tip('测试提示')
    app.processEvents()

    assert not host.kbn_hover_hint.isVisible()
    assert host.kbn_bubble.show_count == 0
    host.close()


class _BubbleSpy:
    def __init__(self):
        self.show_count = 0

    def setText(self, text):
        pass

    def showBubble(self, *args):
        self.show_count += 1
