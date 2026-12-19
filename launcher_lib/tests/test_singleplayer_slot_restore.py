import os
import time
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

import pytest
from PyQt5 import QtWidgets
from launcher_lib.ui import singleplayer_window as sp


@pytest.fixture(autouse=True)
def isolate_page_from_live_game_and_background_jobs(monkeypatch):
    monkeypatch.setattr(sp, 'game_launch_active', lambda *args: False)
    monkeypatch.setattr(sp, 'start_map_cache', lambda *args: None)
    monkeypatch.setattr(sp.SinglePlayerWindow, '_prepare_page_patch', lambda self: None)


@pytest.mark.parametrize('capacity,ai_count,deferred', [
    (2, 0, False), (8, 0, False), (8, 2, False), (2, 0, True)])
def test_restored_ai_count_preserves_available_slots(monkeypatch, capacity, ai_count, deferred):
    app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    content = '[Settings]\nGameMode=0\nMapID=a\nAIPlayers=%d\n' % ai_count
    monkeypatch.setattr(sp, 'load_spawn_cache', lambda *args: content)
    monkeypatch.setattr(sp, 'BackgroundAssets', lambda *args, **kwargs: None)
    monkeypatch.setattr(sp.SinglePlayerWindow, '_get_mix_maps', lambda self: None)
    monkeypatch.setattr(sp.SinglePlayerWindow, '_build_map_list', lambda self: [
        {'name': 'A', 'section': 'a', 'gamemode': '', 'gamemodes': [],
         'maxplayers': capacity}])
    window = sp.SinglePlayerWindow(resource_paths={}, deferred=deferred)
    try:
        if deferred:
            window.show()
            deadline = time.monotonic() + 30
            while not window._content_ready and time.monotonic() < deadline:
                app.processEvents()
                time.sleep(0.005)
            assert window._content_ready
        for index, row in enumerate(window.ai_rows):
            assert row['slot'].isEnabled() == (index < capacity - 1)
            if ai_count <= index < capacity - 1:
                assert row['slot'].currentText() == '无'
                assert not row['country'].isEnabled()
            if index < ai_count:
                assert row['slot'].currentIndex() > 0
                assert row['country'].isEnabled()
    finally:
        window.close()


@pytest.mark.parametrize('deferred', [False, True])
@pytest.mark.parametrize('spectator', [False, True])
def test_local_name_stays_in_one_visible_slot_after_restore_and_profile_refresh(
        monkeypatch, deferred, spectator):
    app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    content = ('[Settings]\nGameMode=0\nMapID=a\nAIPlayers=1\n'
               f'IsSpectator={spectator}\n')
    monkeypatch.setattr(sp, 'load_spawn_cache', lambda *args: content)
    monkeypatch.setattr(sp, 'BackgroundAssets', lambda *args, **kwargs: None)
    monkeypatch.setattr(sp.SinglePlayerWindow, '_prepare_page_patch', lambda self: None)
    monkeypatch.setattr(sp.SinglePlayerWindow, '_get_mix_maps', lambda self: None)
    monkeypatch.setattr(sp.SinglePlayerWindow, '_build_map_list', lambda self: [
        dict(name='A', section='a', gamemode='', gamemodes=[], maxplayers=8)])
    window = sp.SinglePlayerWindow(resource_paths={}, deferred=deferred)
    try:
        if deferred:
            window.show()
            deadline = time.monotonic() + 10
            while not window._content_ready and time.monotonic() < deadline:
                app.processEvents()
                time.sleep(.005)
            assert window._content_ready
        observer = window.option_checkboxes['观察者']
        assert observer.isChecked() == spectator

        def assert_identity(name, observing):
            assert window.player_name_combo.currentText() == name
            assert window.observer_name_label.text() == (name if observing else '')
            expected = window.first_ai_slot_combo if observing else window.player_name_combo
            assert window.first_slot_stack.currentWidget() is expected

        # This is also the name refresh performed by content_ready/profile changes.
        window.update_player_name('中文Player')
        assert_identity('中文Player', spectator)
        for observing in (True, False, True, False):
            observer.setChecked(observing)
            window.update_player_name('新昵称')
            window.update_player_name('新昵称')
            assert_identity('新昵称', observing)
        window._reset_ui_to_defaults()
        window.update_player_name('默认配置玩家')
        assert not observer.isChecked()
        assert_identity('默认配置玩家', False)
    finally:
        window.close()
