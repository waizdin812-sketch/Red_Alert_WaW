import os
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

import pytest
from PyQt5 import QtCore, QtWidgets

from launcher_lib.ui.ui_scaling import ThemeMetrics, VisualScale
from launcher_lib.ui.page_contract import PageHostDispatcher, ResponsivePage


@pytest.fixture(scope='module')
def qt_app():
    return QtWidgets.QApplication.instance() or QtWidgets.QApplication([])


def test_responsive_page_refreshes_metrics_and_size_idempotently(qt_app):
    page = ResponsivePage()
    metrics = ThemeMetrics.from_scale(VisualScale(800))

    page.apply_visual_metrics(metrics)
    page.apply_visual_metrics(metrics)
    page.relayout_for_size(QtCore.QSize(640, 480))

    assert page.visual_metrics is metrics
    assert page.available_size == QtCore.QSize(640, 480)
    assert page.sizePolicy().horizontalPolicy() == QtWidgets.QSizePolicy.Expanding
    assert page.sizePolicy().verticalPolicy() == QtWidgets.QSizePolicy.Expanding


def test_dispatcher_queues_one_refresh_after_layout(qt_app):
    class Page(ResponsivePage):
        def __init__(self):
            super().__init__()
            self.sizes = []

        def relayout_for_size(self, size):
            super().relayout_for_size(size)
            self.sizes.append(QtCore.QSize(size))

    page = Page()
    page.resize(640, 480)
    dispatcher = page.visual_dispatcher
    metrics = ThemeMetrics.from_scale(VisualScale(800))
    dispatcher.set_metrics(metrics)
    dispatcher.request_refresh()
    dispatcher.request_refresh()
    qt_app.processEvents()

    assert page.visual_metrics is metrics
    assert page.sizes == [QtCore.QSize(640, 480)]


def test_page_keeps_metrics_after_reparenting(qt_app):
    page = ResponsivePage()
    parent = QtWidgets.QWidget()
    metrics = ThemeMetrics.from_scale(VisualScale(800))
    page.visual_dispatcher.set_metrics(metrics)
    qt_app.processEvents()
    page.setParent(parent)
    page.resize(320, 240)
    qt_app.processEvents()
    assert page.visual_metrics == metrics
    assert page.available_size == QtCore.QSize(320, 240)


def test_dispatcher_uses_embedded_root_size_for_separate_controller(qt_app):
    controller = ResponsivePage()
    controller.resize(1600, 1300)
    content = QtWidgets.QWidget()
    content.resize(480, 320)
    dispatcher = PageHostDispatcher(content, controller)
    metrics = ThemeMetrics.from_scale(VisualScale(800))
    dispatcher.set_metrics(metrics)
    qt_app.processEvents()
    assert controller.visual_metrics is metrics
    assert controller.available_size == QtCore.QSize(480, 320)


def test_external_theme_change_reapplies_metrics_once_without_refresh_loop(qt_app):
    class Page(ResponsivePage):
        def __init__(self):
            super().__init__()
            self.refresh_count = 0

        def apply_visual_metrics(self, metrics):
            super().apply_visual_metrics(metrics)
            self.refresh_count += 1
            self.setStyleSheet('QWidget { font-size: 12pt; }')

    page = Page()
    page.visual_dispatcher.set_metrics(ThemeMetrics(VisualScale(800)))
    for _ in range(5):
        qt_app.processEvents()
    initial_count = page.refresh_count
    page.setStyleSheet('QWidget { font-size: 28pt; }')
    for _ in range(5):
        qt_app.processEvents()
    assert page.refresh_count == initial_count + 1
    assert page.font().pointSizeF() == 12
    for _ in range(5):
        qt_app.processEvents()
    assert page.refresh_count == initial_count + 1
