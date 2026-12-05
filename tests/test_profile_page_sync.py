"""Profile changes refresh cached pages and only rename default room titles."""
import ast
import os
from pathlib import Path
from types import MethodType, SimpleNamespace
from unittest.mock import Mock
import pytest
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
from PyQt5.QtWidgets import QApplication, QComboBox, QLabel, QLineEdit

ROOT = Path(__file__).resolve().parents[1]

def method(path, name):
    tree = ast.parse((ROOT / path).read_text(encoding='utf-8-sig'))
    node = next(n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef) and n.name == name)
    ns = {}
    exec(compile(ast.Module(body=[node], type_ignores=[]), path, 'exec'), ns)
    return ns[name]

@pytest.mark.parametrize('title,expected', [
    ('World at War的房间','中文Player的房间'),
    ('','中文Player的房间'), ('自定义房间','自定义房间')])
def test_room_default_name_tracks_profile(title, expected):
    app = QApplication.instance() or QApplication([])
    field = QLineEdit(title)
    window = SimpleNamespace(parentWidget=lambda:SimpleNamespace(user_config={'display_name':'中文Player'}),
        player_name='World at War', display_name='', _room_name_input=field,
        _lobby_avatar_cache={}, _refresh_lobby_player_list=Mock(), _is_in_room=False)
    sync = method('launcher_lib/ui/multiplayer_window.py','sync_local_profile')
    sync(window)
    assert field.text() == expected
    sync(window)
    assert field.text() == expected
    assert window.player_name == '中文Player'


def test_profile_sync_does_not_depend_on_home_card():
    window = SimpleNamespace(player_id='old', user_config={'display_name':'新昵称'},
                             _singleplayer_window=Mock(), _multiplayer_window=Mock())
    window.get_player_id = lambda:setattr(window,'player_id',window.user_config['display_name'])
    refresh = method('WAWlauncher.py','_refresh_home_profile_header')
    refresh(window)
    window._singleplayer_window.update_player_name.assert_called_once_with('新昵称')
    window._multiplayer_window.sync_local_profile.assert_called_once()


@pytest.mark.parametrize('observing', [False, True])
def test_singleplayer_name_refresh_respects_observer_mode(observing):
    app = QApplication.instance() or QApplication([])
    combo = QComboBox()
    combo.addItem('World at War')
    label = QLabel('World at War')
    window = SimpleNamespace(player_name_combo=combo, observer_name_label=label,
                             _observer_mode_active=observing)
    window._sync_local_player_slot = MethodType(
        method('launcher_lib/ui/singleplayer_window.py', '_sync_local_player_slot'), window)
    method('launcher_lib/ui/singleplayer_window.py','update_player_name')(window,'中文Player')
    assert combo.currentText() == '中文Player'
    assert label.text() == ('中文Player' if observing else '')
