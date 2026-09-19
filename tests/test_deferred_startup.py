"""First-frame work stays small; navigation and delayed playback remain usable."""
import os
from types import SimpleNamespace
from unittest.mock import Mock

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

import pytest
from PyQt5 import QtCore, QtWidgets

from launcher_lib.core.init_mixin import InitMixin
from launcher_lib.core.game_mixin import GameMixin
from launcher_lib.core.game_update_mixin import GameUpdateMixin
from launcher_lib.core.music_mixin import MusicMixin
from launcher_lib.ui.style_mixin import StyleMixin
from launcher_lib.ui.ui_scaling import ThemeMetrics, VisualScale, BASE_LOGICAL_HEIGHT


@pytest.fixture
def app():
    return QtWidgets.QApplication.instance() or QtWidgets.QApplication([])


class PageHost(InitMixin, GameMixin, GameUpdateMixin, StyleMixin, QtWidgets.QMainWindow):
    def style_change(self):
        pass
    def switch_version(self):
        pass

    def _refresh_screen_height_page_visual_scaling(self):
        pass


def test_hidden_page_uses_latest_theme_on_first_mount(app):
    host = PageHost()
    host._timings = {}
    host._init_ui_components()
    original = host.ui.scrollAreaWidgetContents_3.styleSheet()
    for color in ('red', 'blue'):
        host._set_detached_page_style('scrollAreaWidgetContents_3',
                                     f'background-color: {color};', '_settings_page_attached')
        host._set_settings_frame_style(f'background-color: {color};')
    assert host.ui.scrollAreaWidgetContents_3.styleSheet() == original
    host.ui.tabWidget.setCurrentWidget(host.ui.tab_7)
    assert host.ui.scrollAreaWidgetContents_3.styleSheet() == 'background-color: blue;'
    assert host.ui.frame_4.styleSheet() == 'background-color: blue;'
    host._set_settings_frame_style('background-color: red;')
    assert host.ui.frame_4.styleSheet() == 'background-color: red;'
    host.deleteLater()
    app.sendPostedEvents(None, QtCore.QEvent.DeferredDelete)


def test_theme_sync_does_not_construct_lazy_dialog():
    class Host:
        _kanbanniang_style_window = None

        @property
        def kanbanniang_style_window(self):
            raise AssertionError('Theme synchronization must not create the dialog')

    StyleMixin._apply_theme_to_subwindows(Host(), '')


@pytest.mark.parametrize('title_enabled', [False, True])
def test_menu_root_has_final_ownership_before_ui_population(app, title_enabled):
    from WAWlauncher import Window

    class Host(QtWidgets.QMainWindow):
        _attach_initial_menu_root = Window._attach_initial_menu_root

        def _install_title_bar(self):
            central = self.takeCentralWidget()
            wrapper = QtWidgets.QWidget()
            layout = QtWidgets.QVBoxLayout(wrapper)
            layout.addWidget(QtWidgets.QLabel('title'))
            layout.addWidget(central)
            self.setCentralWidget(wrapper)

    host = Host()
    host.user_config = {'enable_frameless_window': title_enabled}
    central = QtWidgets.QWidget()
    host._attach_initial_menu_root(central)
    assert host.centralWidget() is host._main_stack
    assert host._main_stack.widget(0) is host._main_menu_page
    assert host._main_menu_page is central if not title_enabled else host._main_menu_page.isAncestorOf(central)
    host.deleteLater()
    app.sendPostedEvents(None, QtCore.QEvent.DeferredDelete)


def test_update_placeholder_preserves_index_and_replays_early_notifications(app):
    host = PageHost()
    host._timings = {}
    host._init_ui_components()
    index = host._game_update_tab_index
    count = host.ui.tabWidget.count()
    placeholder = host.ui.tabWidget.widget(index)
    assert host.update_game_ui is None
    host._pending_update_window_open = True
    host._cache_update_window_call('modify_first_run', False)
    host._cache_update_window_call('modify_switch_version', '1.9.4.1')
    host._apply_pending_game_update_calls()
    assert len(host._game_update_state) == 2
    host.ui.tabWidget.setCurrentIndex(index)
    ui = host.update_game_ui
    assert ui is not None
    assert '1.9.4.1' in ui.label_9.text()
    assert '已完成首次下载' in ui.label_6.text()
    assert host._game_update_state == []
    assert host._pending_update_window_open
    assert host.ui.tabWidget.widget(index) is placeholder
    assert host.ui.tabWidget.count() == count
    assert host._ensure_game_update_ready() is ui
    host.deleteLater()
    app.sendPostedEvents(None, QtCore.QEvent.DeferredDelete)


def test_native_pages_attach_on_first_navigation_and_reuse_controller(app):
    host = PageHost()
    host._timings = {}
    host._theme_metrics = ThemeMetrics(VisualScale(BASE_LOGICAL_HEIGHT))
    host._init_ui_components()
    assert not host._native_page_controllers_ready
    assert host.ui.scrollArea_3.widget() is None
    assert host.ui.scrollArea_2.widget() is None
    detail_keys = ('5a_demo128_import', '5b_ui_instance', '5c_setup_ui',
                   '5d_lazy_page_state', '5e_layout_scaling',
                   '5f_page_controllers', '5g_child_window_state', '5h_update_page')
    assert sum(host._timings[key] for key in detail_keys) <= host._timings['5_internal_total']
    host.resize(1100, 800)
    host.show()
    try:
        for page, attribute in (
                (host.ui.tab_7, '_settings_page_controller'),
                (host.ui.tab_5, '_multiplayer_landing_controller'),
                (host.ui.tab_4, '_today_page_controller'),
                (host.ui.tab_6, '_sponsor_page_controller')):
            assert not hasattr(host, attribute)
            index = host.ui.tabWidget.indexOf(page)
            host.ui.tabWidget.setCurrentIndex(index)
            app.processEvents()
            controller = getattr(host, attribute)
            host.ui.tabWidget.setCurrentIndex(0)
            host.ui.tabWidget.setCurrentIndex(index)
            app.processEvents()
            assert getattr(host, attribute) is controller
        assert host.ui.scrollArea_3.widget() is host.ui.scrollAreaWidgetContents_3
        assert host.ui.scrollArea_2.widget() is host.ui.scrollAreaWidgetContents_2
    finally:
        host.hide()
        host.deleteLater()
        app.sendPostedEvents(None, QtCore.QEvent.DeferredDelete)


def test_music_delay_honors_pause_and_closed_window():
    host = SimpleNamespace(isVisible=lambda: True, music_state=0,
                           _today_recommendation_loaded=True, player=Mock())
    MusicMixin._allow_startup_music_autoplay(host)
    host.player.play.assert_not_called()
    host.music_state = 1
    MusicMixin._allow_startup_music_autoplay(host)
    host.player.play.assert_called_once()
    host.player.reset_mock()
    host.isVisible = lambda: False
    MusicMixin._allow_startup_music_autoplay(host)
    host.player.play.assert_not_called()


def test_pause_button_during_delay_cancels_autoplay():
    host = SimpleNamespace(_music_autoplay_ready=False, music_state=1,
                           _persist_music_state=Mock(), _music_play_button=Mock(),
                           player=Mock())
    MusicMixin._music_player_toggle(host)
    assert host.music_state == 0
    host.player.play.assert_not_called()
    host._persist_music_state.assert_called_once()


def test_startup_playback_timers_are_owned_and_scheduled_only_once(app):
    class Host(MusicMixin, QtWidgets.QWidget):
        _start_homepage_playback = Mock()
        _allow_startup_music_autoplay = Mock()

    host = Host()
    host._schedule_startup_playback()
    timer = host._startup_music_timer
    assert timer.parent() is host
    assert timer.interval() == 1000
    assert host._startup_homepage_timer.interval() == 250
    host._schedule_startup_playback()
    assert host._startup_music_timer is timer
    timer.stop()
    host._startup_homepage_timer.stop()


def test_homepage_delay_skips_closed_or_replaced_media():
    host = SimpleNamespace(isVisible=lambda: False, _homepage_playback_pending=True,
                           _load_homepage_playback=Mock(), style_change=Mock())
    MusicMixin._start_homepage_playback(host)
    host._load_homepage_playback.assert_not_called()
    host.isVisible = lambda: True
    host._homepage_playback_pending = False
    MusicMixin._start_homepage_playback(host)
    host._load_homepage_playback.assert_not_called()
