import os
import threading

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

import pytest
from PyQt5 import QtCore, QtGui, QtWidgets

from launcher_lib.core import game_mixin
from launcher_lib.ui import singleplayer_window as sp
from launcher_lib.ui.singleplayer_settings import SinglePlayerSettings, read_random_settings
from launcher_lib.utils import map_preview


@pytest.fixture
def app():
    return QtWidgets.QApplication.instance() or QtWidgets.QApplication([])


def wait_until(predicate, timeout=5000):
    loop = QtCore.QEventLoop()
    timer = QtCore.QTimer()
    timer.timeout.connect(lambda: loop.quit() if predicate() else None)
    timer.start(5)
    QtCore.QTimer.singleShot(timeout, loop.quit)
    if not predicate():
        loop.exec_()
    assert predicate()


def test_preview_image_preserves_rgb_with_unaligned_row_width(monkeypatch):
    raw = bytes([255, 0, 0, 0, 255, 0, 0, 0, 255] * 2)
    monkeypatch.setattr(map_preview, 'decode_format5', lambda *args: raw)
    image = map_preview.build_preview_pixmap((3, 2), ['AA=='], as_image=True)
    assert image.pixelColor(0, 0).getRgb()[:3] == (255, 0, 0)
    assert image.pixelColor(1, 1).getRgb()[:3] == (0, 255, 0)
    assert image.pixelColor(2, 1).getRgb()[:3] == (0, 0, 255)


def test_deferred_page_builds_over_multiple_gui_turns_and_subpages_stay_lazy(app, monkeypatch):
    monkeypatch.setattr(sp, 'load_mix_wav_bytes', lambda *args: {})
    monkeypatch.setattr(sp, 'create_qt_sound_pools', lambda *args, **kwargs: ([[]], []))
    monkeypatch.setattr(sp.SinglePlayerWindow, '_restore_saved_spawn_config', lambda self: None)
    monkeypatch.setattr(sp.SinglePlayerWindow, '_get_mix_maps', lambda self: None)
    window = sp.SinglePlayerWindow(deferred=True, resource_paths={})
    assert not window._content_ready
    assert not hasattr(window, 'map_list_widget')
    ticks = []
    timer = QtCore.QTimer()
    timer.timeout.connect(lambda: ticks.append(1))
    timer.start(1)
    window.show()
    wait_until(lambda: window._content_ready)
    assert not window.option_checkboxes['半透明迷雾'].isChecked()
    timer.stop()
    assert len(ticks) >= 5
    assert not isinstance(window._random_settings, QtWidgets.QWidget)
    assert window._save_load_page is None
    window._open_random_settings()
    assert isinstance(window._random_settings, SinglePlayerSettings)
    assert window._root_stack.currentIndex() == 1
    assert window._root_stack.count() == 3
    window._root_stack.setCurrentIndex(0)
    window._show_save_load_page()
    assert window._save_load_page is not None
    assert window._root_stack.currentIndex() == 2
    assert window._root_stack.count() == 3
    window.close()


def test_lazy_settings_preserve_saved_random_rules():
    config = {'singleplayer_random_map_mode': '4',
              'singleplayer_random_country_mode': 'custom',
              'singleplayer_random_country_pool': ['a', 'missing']}
    state = read_random_settings(config, {'a': {}})
    assert state.map_random_mode == '4'
    assert state.country_random_mode == 'custom'
    assert state.country_random_custom_pool == ['a']


def test_async_preview_reads_off_gui_and_stale_result_does_not_replace_selection(app, monkeypatch):
    monkeypatch.setattr(sp, 'load_mix_wav_bytes', lambda *args: {})
    monkeypatch.setattr(sp.SinglePlayerWindow, '_restore_saved_spawn_config', lambda self: None)
    monkeypatch.setattr(sp.SinglePlayerWindow, '_get_mix_maps', lambda self: object())
    monkeypatch.setattr(sp.SinglePlayerWindow, '_build_map_list', lambda self: [
        {'name': 'A', 'section': 'a', 'gamemode': '', 'gamemodes': [], 'maxplayers': 8},
        {'name': 'B', 'section': 'b', 'gamemode': '', 'gamemodes': [], 'maxplayers': 8}])
    released = threading.Event()
    calls = []

    def load(reader, section, as_image=False):
        assert as_image
        assert QtCore.QThread.currentThread() != app.thread()
        calls.append(section)
        if section == 'a':
            assert released.wait(2)
        image = QtGui.QImage(4, 4, QtGui.QImage.Format_RGB32)
        image.fill(QtGui.QColor('red' if section == 'a' else 'blue'))
        return image

    monkeypatch.setattr(sp, 'get_map_preview_with_positions', load)
    window = sp.SinglePlayerWindow(deferred=True, resource_paths={})
    window.show()
    wait_until(lambda: window._content_ready)
    window.map_list_widget.setCurrentRow(1)
    # Several refreshes must share the same pending request.
    window._get_map_preview('b')
    window._get_map_preview('b')
    QtCore.QTimer.singleShot(20, released.set)
    wait_until(lambda: not window._preview_pending)
    assert calls.count('a') == calls.count('b') == 1
    assert window._current_preview_pixmap.toImage().pixelColor(0, 0).name() == '#0000ff'
    window.close()


def test_back_cancels_pending_launcher_open(app, monkeypatch):
    class Launcher(game_mixin.GameMixin, QtWidgets.QWidget):
        def sound_play(self):
            pass

    window = Launcher()
    window.first_run, window.realpath = '0', 'D:/game'
    window._singleplayer_window = None
    window._main_stack = QtWidgets.QStackedWidget(window)
    window._main_stack.addWidget(QtWidgets.QWidget())
    window._singleplayer_embed_page = QtWidgets.QWidget()
    window._singleplayer_embed_layout = QtWidgets.QVBoxLayout(window._singleplayer_embed_page)
    window._main_stack.addWidget(window._singleplayer_embed_page)
    window._create_singleplayer_window = lambda: pytest.fail('cancelled navigation resumed')
    window._ensure_mix_data_ready = lambda: pytest.fail('UI must not synchronously load MIX')
    window._mix_ready = window._mix_loading = False
    loads = []

    def load_mix():
        loads.append(True)
        window._mix_loading = True

    window._start_deferred_mix_loading = load_mix
    window.start_singleplayer()
    assert window._main_stack.currentIndex() == 1
    window._finish_singleplayer_open()
    assert loads == [True]
    window._exit_embedded_singleplayer()
    done = []
    QtCore.QTimer.singleShot(80, lambda: done.append(True))
    wait_until(lambda: bool(done))
    assert window._main_stack.currentIndex() == 0
    window._mix_ready = True
    window.get_player_id = lambda: None

    def fail_build():
        raise RuntimeError('broken content')

    window._create_singleplayer_window = fail_build
    window.start_singleplayer()
    wait_until(lambda: not window._pending_singleplayer_open)
    assert '加载失败' in window._singleplayer_loading_label.text()
    window.close()


@pytest.mark.parametrize('entry', [
    'skirmish', 'save', 'challenge', 'already_running', 'patch_error', 'spawn_error',
])
def test_game_menus_lock_until_game_exit(app, monkeypatch, tmp_path, entry):
    from PyQt5.QtTest import QTest
    from launcher_lib.core import game_launch

    monkeypatch.setattr(sp, 'BackgroundAssets', lambda *args, **kwargs: None)
    preparations = []
    monkeypatch.setattr(sp.SinglePlayerWindow, '_prepare_page_patch',
                        lambda self: preparations.append(self.realpath))
    monkeypatch.setattr(sp.SinglePlayerWindow, '_restore_saved_spawn_config', lambda self: None)
    monkeypatch.setattr(sp.SinglePlayerWindow, '_get_mix_maps', lambda self: None)
    monkeypatch.setattr(sp.SinglePlayerWindow, '_build_map_list', lambda self: [
        dict(name='A', section='a', gamemode='', gamemodes=[], maxplayers=4)])
    monkeypatch.setattr(sp.QMessageBox, 'warning', lambda *args: None)
    running = entry == 'already_running'
    root = os.path.normcase(os.path.abspath(tmp_path))
    monkeypatch.setattr(game_launch, 'is_game_process_running', lambda **kw: running)
    window = sp.SinglePlayerWindow(resource_paths={})
    window.realpath = root
    window.show()
    window._game_menu_timer.setInterval(10)
    request = []
    window.game_start_requested.connect(request.append)

    def launch(*args, **kwargs):
        if entry == 'spawn_error':
            raise OSError('could not start game')
        monkeypatch.setitem(game_launch._active, root, object())

    monkeypatch.setattr(sp, 'launch_syringe', launch)
    monkeypatch.setattr(window, '_ensure_gamemd_jump_patched', lambda: True)
    monkeypatch.setattr(window, '_generate_spawn_ini', lambda config: True)
    try:
        option = window.option_checkboxes['半透明迷雾']
        window.ai_rows[0]['slot'].setCurrentIndex(1)
        window._set_ai_count(3)
        expected = window._collect_config()
        assert expected['ai_count'] > 0
        if entry == 'already_running':
            assert not preparations
            assert not window.isEnabled()
        elif entry == 'save':
            window._show_save_load_page()
            page = window._save_load_page
            monkeypatch.setattr(page, 'prepare_selected_save', lambda directory: {'load_save': 'slot.sav'})
            page._load_game_btn.setEnabled(True)
            page._load_game_btn.click()
            assert request == [{'load_save': 'slot.sav'}]
            assert not page._save_list_widget.isEnabled()
        elif entry == 'challenge':
            assert window.start_today_challenge(expected)
        else:
            callbacks = []
            monkeypatch.setattr(window, '_wait_for_page_patch', callbacks.append)
            monkeypatch.setattr(window, '_pick_random_map', lambda: True)
            window.start_btn.click()
            assert len(callbacks) == 1
            assert not option.isEnabled()
            callbacks[0](entry != 'patch_error', 'test')
            if entry in ('patch_error', 'spawn_error'):
                assert option.isEnabled() and window.start_btn.isEnabled()
                assert not window._game_menu_timer.isActive()
                return
            assert request[0]['ai_count'] == expected['ai_count']
        assert not window.isEnabled()
        assert not option.isEnabled()
        checked = option.isChecked()
        QTest.mouseClick(option, QtCore.Qt.LeftButton)
        assert option.isChecked() == checked
        assert not window.player_country_combo.isEnabled()
        assert not window._load_save_btn.isEnabled()
        # The injector can finish before gamemd; editing must stay disabled.
        running = True
        if entry != 'already_running':
            del game_launch._active[root]
        prepared_before_show = len(preparations)
        window.hide()
        window.show()
        QTest.qWait(30)
        assert not option.isEnabled()
        assert len(preparations) == prepared_before_show
        running = False
        wait_until(window.isEnabled)
        assert len(preparations) == prepared_before_show + 1
        assert option.isEnabled() and window.start_btn.isEnabled()
        assert window.start_btn.text() == '开始游戏'
        assert not window.ai_rows[-1]['country'].isEnabled()
        assert not window._game_menu_timer.isActive()
    finally:
        window.close()
