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
    assert update_ui.label.minimumWidth() == 0


def test_update_tabs_remain_scrollable_at_narrow_width(qt_app):
    container, update_ui = create_embeddable_widget()
    update_ui.apply_visual_metrics(
        ThemeMetrics.from_scale(VisualScale(BASE_LOGICAL_HEIGHT * 0.5)))
    container.resize(360, 300)
    qt_app.processEvents()
    assert update_ui.tabWidget.tabBar().usesScrollButtons()
    assert not update_ui.tabWidget.tabBar().expanding()


def test_update_buttons_do_not_stretch_across_large_pages(qt_app):
    container, ui = create_embeddable_widget()
    container.show()
    try:
        for factor in (0.5, 1.0, 0.5):
            metrics = ThemeMetrics(VisualScale(BASE_LOGICAL_HEIGHT * factor))
            ui.apply_visual_metrics(metrics)
            for button in ui._metric_buttons:
                ui.tabWidget.setCurrentWidget(button.parentWidget())
                widths = []
                for width in (1000, 2000):
                    container.resize(width, 900)
                    qt_app.processEvents()
                    widths.append(button.width())
                    assert button.width() <= max(metrics.scaled_size(120),
                                                 button.sizeHint().width())
                    assert button.font().pointSizeF() == pytest.approx(metrics.scaled_font(13))
                assert widths[0] == widths[1]
    finally:
        container.close()


def test_all_update_headings_fill_their_page_width(qt_app):
    container, ui = create_embeddable_widget()
    ui.apply_visual_metrics(ThemeMetrics(VisualScale(BASE_LOGICAL_HEIGHT * 0.5)))
    container.show()
    try:
        for page, label in zip(ui._responsive_pages, ui._metric_labels[16]):
            ui.tabWidget.setCurrentWidget(page)
            for width in (900, 1400, 900):
                container.resize(width, 700)
                qt_app.processEvents()
                content = page.contentsRect().marginsRemoved(page.layout().contentsMargins())
                assert abs(label.x() - content.x()) <= 1
                assert abs(label.width() - content.width()) <= 1
                assert label.alignment() == QtCore.Qt.AlignCenter
                assert label.wordWrap()
    finally:
        container.close()


def test_version_text_is_painted_in_label_center(qt_app):
    if qt_app.platformName() != 'windows':
        pytest.skip('Native Windows font rendering check')
    container, ui = create_embeddable_widget()
    ui.apply_visual_metrics(ThemeMetrics(VisualScale(BASE_LOGICAL_HEIGHT)))
    ui.tabWidget.setCurrentWidget(ui.tab)
    container.resize(1600, 700)
    container.show()
    try:
        for text in ('Version 1.7', '<p align="center">Version 1.7</p>'):
            ui.label.setText(text)
            qt_app.processEvents()
            rendered = ui.label.grab().toImage()
            columns = [x for x in range(rendered.width())
                       if any(min(rendered.pixelColor(x, y).getRgb()[:3]) > 180
                              for y in range(rendered.height()))]
            assert columns, 'No text pixels rendered'
            left = min(columns)
            right = rendered.width() - 1 - max(columns)
            assert abs(left - right) <= 6, (left, right)
    finally:
        container.close()


@pytest.mark.parametrize('factor', [0.5, 1.0, 1.5])
def test_help_and_update_tabs_have_the_same_rendered_height(qt_app, factor):
    help_ui = SimpleNamespace()
    help_page = build_game_help_page(help_ui, QtWidgets.QWidget())
    update_container, update_ui = create_embeddable_widget()
    metrics = ThemeMetrics.from_scale(VisualScale(BASE_LOGICAL_HEIGHT * factor))

    help_page.apply_visual_metrics(metrics)
    update_ui.apply_visual_metrics(metrics)
    help_page.resize(1000, 700)
    update_container.resize(1000, 700)
    help_page.show()
    update_container.show()
    qt_app.processEvents()

    assert help_ui.tabWidget_3.tabBar().height() == update_ui.tabWidget.tabBar().height()
    help_page.close()
    update_container.close()
