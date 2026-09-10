import os
from types import SimpleNamespace

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

import pytest
from PyQt5 import QtCore, QtWidgets

from launcher_lib.core import config
from launcher_lib.ui.demo128 import Ui_MainWindow
from launcher_lib.ui.settings_page import SettingsPageController
from launcher_lib.ui.ui_scaling import BASE_LOGICAL_HEIGHT, ThemeMetrics, VisualScale


@pytest.fixture
def settings_page():
    app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    window = QtWidgets.QMainWindow()
    ui = Ui_MainWindow()
    ui.setupUi(window)
    controller = SettingsPageController(SimpleNamespace(ui=ui))
    yield app, window, ui, controller
    window.close()


def test_settings_controls_resize_from_page_width(settings_page):
    _, _, ui, controller = settings_page
    metrics = ThemeMetrics(VisualScale(BASE_LOGICAL_HEIGHT))
    controller.apply_visual_metrics(metrics)

    widths = []
    for page_width in (800, 1400, 800):
        controller.relayout_for_size(QtCore.QSize(page_width, 700))
        widths.append((ui.pushButton_13.width(), ui.comboBox.width()))

    assert widths[1][0] > widths[0][0]
    assert widths[1][1] > widths[0][1]
    assert widths[2] == widths[0]
    normal_buttons = set(controller.BUTTONS) - set(controller.WIDE_BUTTONS)
    assert all(getattr(ui, name).width() == widths[2][0]
               for name in normal_buttons)
    wide_width = widths[2][0] * 2 + metrics.scaled_spacing(
        config.SETTINGS_CONTROL_COLUMN_GAP)
    assert all(getattr(ui, name).width() == wide_width
               for name in controller.WIDE_BUTTONS)
    assert ui.comboBox.width() == wide_width
    assert ui.comboBox_window_style.width() == wide_width
    assert ui.scrollArea_3.widgetResizable()
    assert ui.scrollArea_3.horizontalScrollBarPolicy() == QtCore.Qt.ScrollBarAlwaysOff

    row_widths = {getattr(ui, name).width() for name in controller.ROW_LABELS}
    assert len(row_widths) == 1
    expected = round(
        (800 - metrics.scaled_spacing(config.SETTINGS_CONTENT_HORIZONTAL_RESERVE))
        * config.SETTINGS_LABEL_COLUMN_WIDTH_FACTOR)
    assert row_widths == {expected}


def test_settings_control_heights_follow_visual_metrics(settings_page):
    _, _, ui, controller = settings_page
    small = ThemeMetrics(VisualScale(BASE_LOGICAL_HEIGHT * 0.5))
    large = ThemeMetrics(VisualScale(BASE_LOGICAL_HEIGHT * 1.5))

    controller.apply_visual_metrics(small)
    small_height = ui.pushButton_13.height()
    controller.apply_visual_metrics(large)
    controller.relayout_for_size(QtCore.QSize(800, 700))

    assert ui.pushButton_13.height() > small_height
    assert ui.comboBox.height() >= large.scaled_size(40)
    assert ui.label_25.minimumHeight() == large.scaled_size(100)
    available = 800 - large.scaled_spacing(
        config.SETTINGS_CONTENT_HORIZONTAL_RESERVE)
    assert 'padding-left: %dpx' % round(
        available * config.SETTINGS_LABEL_LEFT_PADDING_FACTOR
    ) in ui.label_84.styleSheet()
