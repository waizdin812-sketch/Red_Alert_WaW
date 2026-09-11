import os
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

import pytest
from PyQt5 import QtWidgets

from launcher_lib.ui.demo128 import Ui_MainWindow
from launcher_lib.ui.multiplayer_landing_page import (
    LANDING_UTILITY_BUTTON_BASE_WIDTH,
    MultiplayerLandingPageController,
)
from launcher_lib.ui.ui_scaling import ThemeMetrics, VisualScale
from launcher_lib.styles.style import OnlineThread_style, OnlineDetectThread_style


@pytest.mark.parametrize('factor', [0.75, 1.0, 1.5])
def test_connection_state_styles_preserve_geometry(factor):
    app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    window = QtWidgets.QMainWindow()
    ui = Ui_MainWindow()
    ui.setupUi(window)
    controller = MultiplayerLandingPageController(ui)
    metrics = ThemeMetrics(VisualScale(1600 / 1.5 * factor))
    controller.apply_visual_metrics(metrics)
    controls = (ui.pushButton_8, ui.comboBox_2)
    heights = tuple(w.height() for w in controls)
    for styles, button_key, combo_key in (
            (OnlineThread_style, 'button_style', 'combo_box_style'),
            (OnlineThread_style, 'button_style_2', 'combo_box_style_2'),
            (OnlineDetectThread_style, 'button_style', 'combo_box_style'),
            (OnlineDetectThread_style, 'button_style', 'combo_box_style_connected'),
            (OnlineThread_style, 'button_style', 'combo_box_style_3')):
        ui.pushButton_8.setDisabled(True)
        ui.pushButton_8.setText('Connecting...')
        ui.pushButton_8.setStyleSheet(styles[button_key])
        ui.comboBox_2.setStyleSheet(styles[combo_key])
        app.processEvents()
        assert tuple(w.height() for w in controls) == heights
        for widget, font in zip(controls, (13, 14)):
            assert widget.font().pointSizeF() == pytest.approx(
                metrics.scaled_font(font), abs=0.01)
            assert widget.styleSheet().count('/* task-a-multiplayer-landing */') == 1
    window.close()


def test_landing_utility_buttons_keep_scaled_fixed_width():
    app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    window = QtWidgets.QMainWindow()
    ui = Ui_MainWindow()
    ui.setupUi(window)
    release = QtWidgets.QPushButton('解除占用网卡', ui.scrollAreaWidgetContents_2)
    release.setObjectName('pushButton_release_network')
    ui.pushButton_release_network = release
    ui.horizontalLayout_35.insertWidget(2, release)
    controller = MultiplayerLandingPageController(ui)
    metrics = ThemeMetrics(VisualScale(1080))
    controller.apply_visual_metrics(metrics)

    expected = metrics.scaled_size(LANDING_UTILITY_BUTTON_BASE_WIDTH)
    for button in (ui.pushButton_9, ui.pushButton_59, release):
        assert button.minimumWidth() == expected
        assert button.maximumWidth() == expected
        assert button.sizePolicy().horizontalPolicy() == QtWidgets.QSizePolicy.Fixed
    window.close()
