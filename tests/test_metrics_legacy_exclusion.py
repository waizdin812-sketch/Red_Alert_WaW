import os
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

from types import SimpleNamespace, MethodType
from PyQt5 import QtWidgets
from WAWlauncher import Window
from launcher_lib.ui.metrics_widgets import apply_control_metrics
from launcher_lib.ui.lobby_styles import lobby_button_style
from launcher_lib.ui.ui_scaling import ThemeMetrics, VisualScale


def test_legacy_adapter_leaves_explicit_metrics_control_unchanged():
    app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    host = SimpleNamespace()
    host._screen_height_page_widget_state = MethodType(Window._screen_height_page_widget_state, host)
    host._screen_height_page_text_widget = Window._screen_height_page_text_widget
    host._scaled_visual_size = Window._scaled_visual_size
    button = QtWidgets.QPushButton('Connect')
    legacy = QtWidgets.QPushButton('Legacy')
    legacy.setFixedSize(100, 40)
    metrics = ThemeMetrics(VisualScale(800))
    apply_control_metrics(button, metrics, style_factory=lobby_button_style)
    before = (button.styleSheet(), button.minimumSize(), button.maximumSize(), button.font())
    for factor in (0.5, 1.2, 0.5):
        Window._apply_screen_height_page_widget(host, button, factor)
        assert (button.styleSheet(), button.minimumSize(), button.maximumSize(), button.font()) == before
    Window._apply_screen_height_page_widget(host, legacy, 0.5)
    assert legacy.minimumHeight() == 20
    assert legacy.maximumHeight() == 20
