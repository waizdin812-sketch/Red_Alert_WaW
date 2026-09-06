import os
import re
from types import SimpleNamespace

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

import pytest
from PyQt5 import QtWidgets

from WAWlauncher import Window


class _GameHelpScalingHarness:
    _scaled_visual_size = staticmethod(Window._scaled_visual_size)
    _runtime_stylesheet_base = staticmethod(Window._runtime_stylesheet_base)
    _scale_rich_text_html = Window._scale_rich_text_html
    _scale_game_help_html = Window._scale_game_help_html
    _apply_game_help_visual_scaling = Window._apply_game_help_visual_scaling

    def __init__(self, ui):
        self.ui = ui


@pytest.fixture(scope='module')
def qt_app():
    return QtWidgets.QApplication.instance() or QtWidgets.QApplication([])


def _html_point_sizes(text_browser):
    return [float(value) for value in re.findall(
        r'font-size\s*:\s*([0-9]+(?:\.[0-9]+)?)pt',
        text_browser.toHtml(), re.IGNORECASE)]


def test_game_help_scaling_is_safe_before_lazy_page_is_built(qt_app):
    result = _GameHelpScalingHarness(SimpleNamespace())._apply_game_help_visual_scaling(0.5)

    assert result == {
        'tab_widget': None,
        'tab_bar': None,
        'text_browsers': [],
    }


def test_game_help_html_scaling_uses_original_sizes_without_compounding(qt_app):
    browser = QtWidgets.QTextBrowser()
    browser.setHtml('<span style="font-size: 12pt;">Text</span>')
    harness = _GameHelpScalingHarness(SimpleNamespace(
        textBrowser_11=browser,
        textBrowser_13=None,
    ))

    harness._apply_game_help_visual_scaling(0.5)
    harness._apply_game_help_visual_scaling(0.5)
    assert 6.0 in _html_point_sizes(browser)
    assert 3.0 not in _html_point_sizes(browser)

    harness._apply_game_help_visual_scaling(2.0)
    assert 24.0 in _html_point_sizes(browser)


def test_game_help_tab_runtime_stylesheet_is_idempotent(qt_app):
    tab_widget = QtWidgets.QTabWidget()
    tab_widget.setObjectName('tabWidget_3')
    tab_widget.setStyleSheet('QTabBar::tab { color: white; }')
    tab_widget.addTab(QtWidgets.QWidget(), 'Install')
    ui = SimpleNamespace(
        tabWidget_3=tab_widget,
        textBrowser_11=None,
        textBrowser_13=None,
    )
    harness = _GameHelpScalingHarness(ui)

    harness._apply_game_help_visual_scaling(0.5)
    harness._apply_game_help_visual_scaling(0.5)

    style = tab_widget.styleSheet()
    assert style.count('/* runtime-game-help-tab-scale */') == 1
    assert 'QTabBar::tab { color: white; }' in style
    assert 'min-width: 82px' in style
    assert 'min-height: 18px' in style
    assert 'font-size: 6.000000pt' in style
