import os
import time
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

import pytest
from PyQt5 import QtWidgets
from launcher_lib.ui import singleplayer_window as sp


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
