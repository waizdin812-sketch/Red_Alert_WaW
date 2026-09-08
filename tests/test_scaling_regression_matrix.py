import os
from types import SimpleNamespace

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

import pytest
from PyQt5 import QtCore, QtWidgets

from WAWlauncher import Window
from launcher_lib.ui.page_contract import PageHostDispatcher, ResponsivePage
from launcher_lib.ui.ui_scaling import ThemeMetrics, VisualScale


@pytest.mark.parametrize(
    'width,height,dpi,dpr',
    [
        (1920, 1080, 96, 1.0),
        (2560, 1080, 144, 1.5),
        (2560, 1440, 120, 1.25),
        (3840, 2160, 192, 2.0),
    ],
)
def test_host_dispatches_one_metrics_snapshot_without_legacy_recursion(
        width, height, dpi, dpr):
    app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    page = ResponsivePage()
    content = QtWidgets.QWidget()
    content.resize(900, 600)
    dispatcher = PageHostDispatcher(content, page)

    class Screen:
        def geometry(self):
            return SimpleNamespace(height=lambda: height, width=lambda: width)

        def logicalDotsPerInchY(self):
            return dpi

        def devicePixelRatio(self):
            return dpr

    legacy_calls = []
    host = SimpleNamespace(
        screen=lambda: Screen(),
        _screen_height_visual_context=Window._screen_height_visual_context,
        _theme_metrics_for_screen=lambda screen: ThemeMetrics.from_scale(
            VisualScale.from_screen(screen)),
        _apply_additional_page_visual_scaling=lambda factor: legacy_calls.append(factor),
        _log_additional_page_visual_metrics=lambda *args: None,
        _main_stack=QtWidgets.QStackedWidget(),
    )
    wrapper = QtWidgets.QWidget()
    host._main_stack.addWidget(wrapper)
    content.setParent(wrapper)

    Window._refresh_screen_height_page_visual_scaling(host)
    app.processEvents()

    assert legacy_calls == []
    assert page.visual_metrics.scale.logical_height == height
    assert page.visual_metrics.scale.logical_dpi == dpi
    assert page.visual_metrics.scale.dpr == dpr


def test_responsive_page_contract_survives_resize_and_reparent():
    app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    first_host = QtWidgets.QWidget()
    second_host = QtWidgets.QWidget()

    class RecordingPage(ResponsivePage):
        def relayout_for_size(self, size):
            self.last_layout_size = QtCore.QSize(size)

    page = RecordingPage(first_host)
    dispatcher = PageHostDispatcher(page)
    metrics = ThemeMetrics.from_scale(VisualScale(1080, 144, 1.5, 2560))
    dispatcher.set_metrics(metrics)

    for host, size in ((first_host, QtCore.QSize(480, 360)),
                       (second_host, QtCore.QSize(1000, 700)),
                       (first_host, QtCore.QSize(640, 480))):
        page.setParent(host)
        page.resize(size)
        dispatcher.request_refresh()
        app.processEvents()
        assert page.visual_metrics is metrics
        assert page.last_layout_size == size
        assert page.property('responsivePageManaged') is True


@pytest.mark.parametrize('size', [QtCore.QSize(480, 360),
                                  QtCore.QSize(640, 480),
                                  QtCore.QSize(1000, 700),
                                  QtCore.QSize(1600, 900)])
def test_non_scrollable_page_controls_stay_inside_content_rect(size):
    app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    page = ResponsivePage()
    layout = QtWidgets.QVBoxLayout(page)
    layout.addWidget(QtWidgets.QLabel('标题'))
    row = QtWidgets.QHBoxLayout()
    row.addWidget(QtWidgets.QLineEdit())
    row.addWidget(QtWidgets.QPushButton('操作'))
    layout.addLayout(row)
    page.resize(size)
    page.show()
    app.processEvents()
    page.layout().activate()
    bounds = page.contentsRect()
    for child in page.findChildren(QtWidgets.QWidget):
        if child is page or isinstance(child, QtWidgets.QScrollArea):
            continue
        top_left = child.mapTo(page, QtCore.QPoint(0, 0))
        rect = QtCore.QRect(top_left, child.size())
        assert bounds.contains(rect), (size, child.objectName(), rect, bounds)
