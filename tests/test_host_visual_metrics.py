"""Screen changes must replace the previous metrics snapshot."""
import os
from types import SimpleNamespace

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

from WAWlauncher import Window
from PyQt5 import QtWidgets
from launcher_lib.ui.page_contract import PageHostDispatcher, ResponsivePage


def test_host_refresh_replaces_metrics_after_screen_change():
    class Screen:
        height = 800

        def geometry(self):
            return SimpleNamespace(height=lambda: self.height, width=lambda: 1280)

        def logicalDotsPerInchY(self):
            return 96

        def devicePixelRatio(self):
            return 1.5

    screen = Screen()
    applied = []
    host = SimpleNamespace(
        screen=lambda: screen,
        _screen_height_visual_context=Window._screen_height_visual_context,
        _apply_additional_page_visual_scaling=lambda factor: {},
        _log_additional_page_visual_metrics=lambda *args: None,
        _multiplayer_window=SimpleNamespace(apply_visual_metrics=applied.append),
    )
    Window._refresh_screen_height_page_visual_scaling(host)
    screen.height = 1080
    Window._refresh_screen_height_page_visual_scaling(host)
    assert applied[0].scale.logical_height == 800
    assert applied[1].scale.logical_height == 1080
    assert applied[1] == host._theme_metrics


def test_host_refresh_reaches_registered_content_inside_stack_wrapper():
    app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    stack = QtWidgets.QStackedWidget()
    wrapper = QtWidgets.QWidget()
    stack.addWidget(wrapper)
    content = QtWidgets.QWidget(wrapper)
    controller = ResponsivePage()
    dispatcher = PageHostDispatcher(content, controller)
    host = SimpleNamespace(
        screen=app.primaryScreen,
        _screen_height_visual_context=Window._screen_height_visual_context,
        _apply_additional_page_visual_scaling=lambda factor: {},
        _log_additional_page_visual_metrics=lambda *args: None,
        _main_stack=stack,
    )
    Window._refresh_screen_height_page_visual_scaling(host)
    app.processEvents()
    assert controller.visual_metrics is host._theme_metrics
