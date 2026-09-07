import os
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

from PyQt5 import QtWidgets
from launcher_lib.ui.multiplayer_window import MultiPlayerWindow
from launcher_lib.ui.ui_scaling import ThemeMetrics, VisualScale
from launcher_lib.styles.style import SKIRMISH_START_BUTTON_STYLE, SKIRMISH_BUTTON_STYLE


def test_ready_state_changes_preserve_metrics_without_stylesheet_growth():
    app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    class Room(MultiPlayerWindow):
        def __init__(self):
            QtWidgets.QDialog.__init__(self)
            self._btn_ready = QtWidgets.QPushButton('Ready', self)
    room = Room()
    room._theme_metrics = ThemeMetrics.from_scale(VisualScale(800))
    styles = {}
    for ready in (False, True, False, True):
        room._set_ready_button_style(ready)
        room._btn_ready.ensurePolished()
        app.processEvents()
        assert abs(room._btn_ready.font().pointSizeF() -
                   room._theme_metrics.scaled_font(13)) < 0.001
        style = room._btn_ready.styleSheet()
        if ready in styles:
            assert style == styles[ready]
        styles[ready] = style


def test_metrics_refresh_leaves_enough_height_for_ready_button_text():
    app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    class Room(MultiPlayerWindow):
        def __init__(self):
            QtWidgets.QDialog.__init__(self)
            self._btn_ready = QtWidgets.QPushButton('Cancel readiness', self)
    room = Room()
    host = QtWidgets.QWidget()
    layout = QtWidgets.QVBoxLayout(host)
    layout.addWidget(room._btn_ready)
    host.show()
    for height in (600, 1080, 600):
        room.apply_visual_metrics(ThemeMetrics.from_scale(VisualScale(height)))
        app.processEvents()
        button = room._btn_ready
        assert button.height() >= button.minimumSizeHint().height()
    host.hide()
    host.deleteLater()


def test_room_action_styles_follow_each_metrics_snapshot():
    app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    class Room(MultiPlayerWindow):
        def __init__(self):
            QtWidgets.QDialog.__init__(self)
            self._btn_start_game = QtWidgets.QPushButton('Start', self)
            self._btn_start_game.setStyleSheet(SKIRMISH_START_BUTTON_STYLE)
            self._btn_leave_room = QtWidgets.QPushButton('Leave', self)
            self._btn_leave_room.setStyleSheet(SKIRMISH_BUTTON_STYLE)
    room = Room()
    for height in (600, 1080, 600):
        metrics = ThemeMetrics.from_scale(VisualScale(height))
        room.apply_visual_metrics(metrics)
        app.processEvents()
        for button, font in ((room._btn_start_game, 14), (room._btn_leave_room, 12)):
            assert abs(button.font().pointSizeF() - metrics.scaled_font(font)) < 0.001
            assert button.height() >= button.minimumSizeHint().height()
