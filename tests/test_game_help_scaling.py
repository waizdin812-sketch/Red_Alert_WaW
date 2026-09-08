import os
import re
from types import SimpleNamespace

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

import pytest
from PyQt5 import QtCore, QtWidgets

from launcher_lib.ui.game_help_page import build_game_help_page
from launcher_lib.ui.update_game import create_embeddable_widget
from launcher_lib.ui.ui_scaling import BASE_LOGICAL_HEIGHT, ThemeMetrics, VisualScale


@pytest.fixture(scope='module')
def qt_app():
    return QtWidgets.QApplication.instance() or QtWidgets.QApplication([])


def _html_point_sizes(widget):
    return [float(value) for value in re.findall(
        r'font-size\s*:\s*([0-9]+(?:\.[0-9]+)?)pt',
        widget.toHtml(), re.IGNORECASE)]


def test_game_help_page_metrics_are_idempotent(qt_app):
    ui = SimpleNamespace()
    build_game_help_page(ui, QtWidgets.QWidget())
    page = ui.tab_3
    browser = ui.textBrowser_11
    browser.setHtml('<span style="font-size: 12pt;">Text</span>')

    small = ThemeMetrics.from_scale(VisualScale(BASE_LOGICAL_HEIGHT * 0.5))
    large = ThemeMetrics.from_scale(VisualScale(BASE_LOGICAL_HEIGHT * 2.0))
    page.apply_visual_metrics(small)
    page.apply_visual_metrics(small)
    assert 6.0 in _html_point_sizes(browser)
    assert 3.0 not in _html_point_sizes(browser)

    page.apply_visual_metrics(large)
    assert 24.0 in _html_point_sizes(browser)


def test_embedded_update_controls_use_explicit_metrics(qt_app):
    container, update_ui = create_embeddable_widget()
    metrics = ThemeMetrics.from_scale(VisualScale(BASE_LOGICAL_HEIGHT * 0.5))
    update_ui.apply_visual_metrics(metrics)
    update_ui.relayout_for_size(QtCore.QSize(480, 360))

    for name in ('pushButton_3', 'pushButton', 'pushButton_2',
                 'pushButton_4', 'pushButton_5'):
        control = getattr(update_ui, name)
        assert control.minimumWidth() == 50
        assert control.height() >= metrics.scaled_size(40)
    for name in ('lineEdit_3', 'lineEdit_2', 'lineEdit'):
        assert getattr(update_ui, name).height() >= metrics.scaled_size(30)
    for name in ('progressBar_2', 'progressBar', 'progressBar_3'):
        control = getattr(update_ui, name)
        assert control.minimumWidth() == 0
        assert control.height() >= metrics.scaled_size(25)


def test_update_tabs_remain_scrollable_at_narrow_width(qt_app):
    container, update_ui = create_embeddable_widget()
    update_ui.apply_visual_metrics(
        ThemeMetrics.from_scale(VisualScale(BASE_LOGICAL_HEIGHT * 0.5)))
    container.resize(360, 300)
    qt_app.processEvents()
    assert update_ui.tabWidget.tabBar().usesScrollButtons()
    assert not update_ui.tabWidget.tabBar().expanding()
