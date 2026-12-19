from types import SimpleNamespace
from unittest.mock import Mock
import configparser
import pytest
from launcher_lib.core.mp_spawn_config import build_spawn_ini_contents
from test_multiplayer_paths import method

def test_solo_host_can_start_without_ai():
    button = Mock()
    room = SimpleNamespace(_is_host=True, _room_game_status='waiting',
        _btn_start_game=button, _my_player_id='host',
        _room_players={'host': {'ready': False}})
    method('_update_start_button_state')(room)
    button.setEnabled.assert_called_once_with(True)
    result = build_spawn_ini_contents(
        [dict(player_id='host', name='Host', ip='10.128.22.10', config={})],
        [], {}, {'red': 0}, {'map_maxplayers': 5})
    assert set(result) == {'host'}
    ini = configparser.ConfigParser()
    ini.read_string(result['host'])
    assert ini.getint('Settings', 'PlayerCount') == 1
    assert not any(s.startswith('Other') for s in ini.sections())

def test_empty_room_still_rejected():
    with pytest.raises(ValueError, match='房间内没有玩家'):
        build_spawn_ini_contents([], [], {}, {}, {})

def test_solo_host_cannot_restart_running_game():
    button = Mock()
    room = SimpleNamespace(_is_host=True, _room_game_status='playing',
                           _btn_start_game=button)
    method('_update_start_button_state')(room)
    button.setEnabled.assert_called_once_with(False)

