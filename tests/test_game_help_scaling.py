import os
import re
from types import SimpleNamespace

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

import pytest
from PyQt5 import QtCore, QtWidgets

from WAWlauncher import Window
from launcher_lib.ui.update_game import create_embeddable_widget


class _GameHelpScalingHarness:
    _scaled_visual_size = staticmethod(Window._scaled_visual_size)
    _runtime_stylesheet_base = staticmethod(Window._runtime_stylesheet_base)
    _scale_rich_text_html = Window._scale_rich_text_html
    _scale_rich_text_widget = Window._scale_rich_text_widget
    _scale_game_help_html = Window._scale_game_help_html
    _apply_game_help_visual_scaling = Window._apply_game_help_visual_scaling
    _screen_height_page_roots = Window._screen_height_page_roots
    _screen_height_page_text_widget = staticmethod(
        Window._screen_height_page_text_widget)
    _screen_height_page_widget_state = Window._screen_height_page_widget_state
    _apply_screen_height_page_widget = Window._apply_screen_height_page_widget
    _update_tab_base_dimensions = Window._update_tab_base_dimensions
    _apply_screen_height_page_tab_widget = Window._apply_screen_height_page_tab_widget
    _apply_additional_page_visual_scaling = Window._apply_additional_page_visual_scaling

    def __init__(self, ui):
        self.ui = ui


@pytest.fixture(scope='module')
def qt_app():
    return QtWidgets.QApplication.instance() or QtWidgets.QApplication([])


def _html_point_sizes(widget):
    content = widget.toHtml() if hasattr(widget, 'toHtml') else widget.text()
    return [float(value) for value in re.findall(
        r'font-size\s*:\s*([0-9]+(?:\.[0-9]+)?)pt',
        content, re.IGNORECASE)]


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


def test_secondary_page_controls_scale_fonts_sizes_and_label_html(qt_app):
    root = QtWidgets.QWidget()
    label = QtWidgets.QLabel(root)
    label.setObjectName('secondary_label')
    label.setStyleSheet('color: white; font: 20pt Arial;')
    label.setMinimumSize(100, 40)
    label.setMaximumSize(200, 80)
    label.setText('<span style="font-size: 14pt;">Text</span>')
    button = QtWidgets.QPushButton('Run', root)
    button.setObjectName('secondary_button')
    button.setStyleSheet('font: 12pt Arial;')
    button.setMinimumSize(120, 40)
    button.setIconSize(QtCore.QSize(24, 24))

    harness = _GameHelpScalingHarness(SimpleNamespace(
        tab_5=root,
        scrollAreaWidgetContents_2=None,
        tab_6=None,
        tab_7=None,
        scrollAreaWidgetContents_3=None,
    ))
    harness.update_game_ui = None

    harness._apply_additional_page_visual_scaling(0.5)
    assert (label.minimumWidth(), label.minimumHeight()) == (50, 20)
    assert (label.maximumWidth(), label.maximumHeight()) == (100, 40)
    assert 'font: 10.000000pt' in label.styleSheet()
    assert 'color: white' in label.styleSheet()
    assert 7.0 in _html_point_sizes(label)
    assert button.minimumHeight() == 20
    assert 'font: 6.000000pt' in button.styleSheet()
    assert (button.iconSize().width(), button.iconSize().height()) == (12, 12)

    harness._apply_additional_page_visual_scaling(0.5)
    assert (label.minimumWidth(), label.minimumHeight()) == (50, 20)
    assert 3.5 not in _html_point_sizes(label)
    # The runtime stylesheet must continue to use the original 20pt
    # declaration on every pass, rather than multiplying the previous 10pt
    # result again.
    assert 'font: 10.000000pt' in label.styleSheet()
    assert 'color: white' in label.styleSheet()


def test_secondary_page_adapter_discovers_embedded_update_controls(qt_app):
    root = QtWidgets.QTabWidget()
    root.setObjectName('tabWidget_update')
    update_tab = QtWidgets.QWidget()
    root.addTab(update_tab, 'First download')
    update_label = QtWidgets.QLabel(update_tab)
    update_label.setObjectName('update_label')
    update_label.setStyleSheet('font: 16pt Arial;')
    update_button = QtWidgets.QPushButton('Download', update_tab)
    update_button.setObjectName('update_button')
    update_button.setStyleSheet('font: 12pt Arial;')
    update_ui = SimpleNamespace(tabWidget=root)
    harness = _GameHelpScalingHarness(SimpleNamespace(
        tab_5=None, scrollAreaWidgetContents_2=None,
        tab_6=None, tab_7=None, scrollAreaWidgetContents_3=None,
    ))
    harness.update_game_ui = update_ui

    result = harness._apply_additional_page_visual_scaling(0.75)

    assert result['game_update']
    assert 'font: 12.000000pt' in update_label.styleSheet()
    assert 'font: 9.000000pt' in update_button.styleSheet()
    assert 'font-size: 9.000000pt' in root.styleSheet()


def test_update_page_control_dimensions_scale_from_stylesheet_baseline(qt_app):
    """The five update tabs keep explicit QSS dimensions proportional."""
    root = QtWidgets.QTabWidget()
    root.setObjectName('tabWidget_update')
    page = QtWidgets.QWidget()
    root.addTab(page, 'First download')
    button = QtWidgets.QPushButton('Download', page)
    button.setObjectName('pushButton_3')
    button.setStyleSheet(
        '#pushButton_3 { min-width: 120px; min-height: 40px; '
        'width: 140px; height: 44px; border-width: 2px; '
        'font: 12pt Arial; }')
    harness = _GameHelpScalingHarness(SimpleNamespace(
        tab_5=None, scrollAreaWidgetContents_2=None,
        tab_6=None, tab_7=None, scrollAreaWidgetContents_3=None,
    ))
    harness.update_game_ui = SimpleNamespace(tabWidget=root)

    harness._apply_additional_page_visual_scaling(0.5)
    style = button.styleSheet()
    assert 'min-width: 60px' in style
    assert 'min-height: 20px' in style
    assert 'width: 70px' in style
    assert 'height: 22px' in style
    assert 'border-width: 2px' in style

    # A second pass starts from the original declarations, not the 0.5x CSS.
    harness._apply_additional_page_visual_scaling(0.5)
    assert button.styleSheet().count('min-width: 60px') == 1
    assert 'width: 70px' in button.styleSheet()


def test_embedded_update_tabs_scale_all_action_control_sizes(qt_app):
    container, update_ui = create_embeddable_widget()
    harness = _GameHelpScalingHarness(SimpleNamespace(
        tab_5=None, scrollAreaWidgetContents_2=None,
        tab_6=None, tab_7=None, scrollAreaWidgetContents_3=None,
    ))
    harness.update_game_ui = update_ui

    harness._apply_additional_page_visual_scaling(0.5)
    for name in ('pushButton_3', 'pushButton', 'pushButton_2',
                 'pushButton_4', 'pushButton_5'):
        control = getattr(update_ui, name)
        assert (control.minimumWidth(), control.minimumHeight()) == (60, 20)
    for name in ('lineEdit_3', 'lineEdit_2', 'lineEdit'):
        assert getattr(update_ui, name).minimumHeight() == 15
    for name in ('progressBar_2', 'progressBar', 'progressBar_3'):
        control = getattr(update_ui, name)
        assert (control.minimumWidth(), control.minimumHeight()) == (150, 12)


def test_settings_and_multiplayer_control_corner_radius_scales_idempotently(qt_app):
    root = QtWidgets.QWidget()
    button = QtWidgets.QPushButton('Run', root)
    button.setObjectName('settings_button')
    button.setStyleSheet(
        '#settings_button { border-radius: 15px; font: 12pt Arial; }')
    combo = QtWidgets.QComboBox(root)
    combo.setObjectName('multiplayer_combo')
    combo.setStyleSheet(
        '#multiplayer_combo { border-radius: 12px; font: 12pt Arial; }')
    harness = _GameHelpScalingHarness(SimpleNamespace(
        tab_5=root,
        scrollAreaWidgetContents_2=None,
        tab_6=None,
        tab_7=None,
        scrollAreaWidgetContents_3=None,
    ))
    harness.update_game_ui = None

    harness._apply_additional_page_visual_scaling(0.5)
    assert 'border-radius: 8px' in button.styleSheet()
    assert 'border-radius: 6px' in combo.styleSheet()

    harness._apply_additional_page_visual_scaling(0.5)
    assert button.styleSheet().count('border-radius: 8px') == 1
    assert combo.styleSheet().count('border-radius: 6px') == 1


def test_combo_dropdown_and_arrow_image_dimensions_scale(qt_app):
    root = QtWidgets.QWidget()
    combo = QtWidgets.QComboBox(root)
    combo.setObjectName('comboBox_2')
    combo.setStyleSheet(
        '#comboBox_2 { border-radius: 12px; }\n'
        '#comboBox_2::drop-down { width: 50px; height: 30px; }\n'
        '#comboBox_2::down-arrow { image: url(down.png); '
        'width: 30px; height: 25px; }')
    harness = _GameHelpScalingHarness(SimpleNamespace(
        tab_5=root,
        scrollAreaWidgetContents_2=None,
        tab_6=None,
        tab_7=None,
        scrollAreaWidgetContents_3=None,
    ))
    harness.update_game_ui = None

    harness._apply_additional_page_visual_scaling(0.5)
    style = combo.styleSheet()
    assert '#comboBox_2::drop-down { width: 25px; height: 15px; }' in style
    assert '#comboBox_2::down-arrow { image: url(down.png); width: 18px; height: 15px;' in style
    assert 'subcontrol-position: center; right: 1px;' in style


def test_update_tabs_are_four_fifths_of_install_tab_width_and_same_height(qt_app):
    help_tabs = QtWidgets.QTabWidget()
    help_tabs.setStyleSheet(
        'QTabBar::tab { min-width: 100px; min-height: 40px; }')
    help_tabs.addTab(QtWidgets.QWidget(), 'Install')
    update_tabs = QtWidgets.QTabWidget()
    update_tabs.addTab(QtWidgets.QWidget(), 'First download')
    harness = _GameHelpScalingHarness(SimpleNamespace(
        tabWidget_3=help_tabs,
        tab_5=None, scrollAreaWidgetContents_2=None,
        tab_6=None, tab_7=None, scrollAreaWidgetContents_3=None,
    ))
    harness.update_game_ui = SimpleNamespace(tabWidget=update_tabs)

    harness._apply_screen_height_page_tab_widget(update_tabs, 0.5)
    style = update_tabs.tabBar().styleSheet()
    assert 'width: 65px' in style
    assert 'min-width: 65px' in style
    assert 'max-width: 65px' in style
    assert 'height: 15px' in style
    assert 'min-height: 15px' in style
    assert 'max-height: 15px' in style

    harness._apply_screen_height_page_tab_widget(update_tabs, 0.5)
    assert update_tabs.tabBar().styleSheet().count(
        '/* runtime-page-tab-bar-scale */') == 1
