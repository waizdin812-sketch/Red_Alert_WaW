import configparser
from unittest.mock import Mock

import pytest

from launcher_lib.core.mp_spawn_config import (
    build_spawn_ini_contents, check_received_save, check_multiplayer_save,
)
from test_multiplayer_paths import method


def make_save(root):
    directory = root / 'Saved Games'
    directory.mkdir()
    path = directory / 'SAVEGAME.NET'
    path.write_bytes(bytes.fromhex('D0CF11E0A1B11AE1') + bytes(504))
    return path


def test_room_load_keeps_each_local_player_and_peer(tmp_path):
    players = [dict(player_id=i, name=i, ip=f'10.0.0.{n}')
               for n, i in enumerate(('host', 'guest'), 1)]
    make_save(tmp_path)
    for name in (None, 'SAVEGAME.NET'):
        configs = build_spawn_ini_contents(players, [], {}, {'red': 0, 'blue': 1},
                                          {'map_maxplayers': 2, 'save_game_name': name})
        for local, other in zip(players, reversed(players)):
            content = configs[local['player_id']]
            assert check_received_save(tmp_path, content) == name
            ini = configparser.ConfigParser()
            ini.read_string(content)
            assert ini['Settings']['Name'] == local['name']
            assert ini['Other1']['Ip'] == other['ip']
            assert ini['Other1']['Name'] == other['name']
            assert ini.getboolean('Settings', 'LoadSaveGame', fallback=False) == bool(name)


@pytest.mark.parametrize('name', ['../bad.NET', r'..\bad.NET', 'x.SAV', 'x\ny.NET',
                                  'x' * 56 + '.NET', 'C:evil.NET'])
def test_invalid_name(tmp_path, name):
    with pytest.raises(ValueError, match='存档名无效'):
        check_multiplayer_save(tmp_path, name)


def test_client_only_confirms_after_local_save_check(tmp_path):
    prepare = method('_on_game_starting', _msg_critical=Mock(),
                     validate_multiplayer_port=lambda *args: True,
                     validate_peer_routes=lambda *args: [])
    window = Mock(realpath=str(tmp_path))
    content = '[Settings]\nLoadSaveGame=Yes\nSaveGameName=SAVEGAME.NET\n'
    prepare(window, 'missing', content)
    window._room_client.send_game_ready.assert_not_called()
    window._set_game_ui_locked.assert_called_with(False)
    assert '缺少' in window._room_client.send_game_prepare_failed.call_args.args[1]
    assert not (tmp_path / 'spawn.ini').exists()
    path = make_save(tmp_path)
    prepare(window, 'found', content)
    window._room_client.send_game_ready.assert_called_once_with('found')
    method('_on_game_cancelled')(window, 'found', '另一端缺档')
    window._set_game_ui_locked.assert_called_with(False)
    assert window._room_game_status == 'waiting'
    path.write_bytes(b'broken')
    prepare(window, 'broken', content)
    assert '文件头' in window._room_client.send_game_prepare_failed.call_args.args[1]
    assert window._prepared_client_game_id is None


def test_host_resume_skips_random_map_and_waits_for_guest(tmp_path):
    make_save(tmp_path)
    (tmp_path / 'spawnmap.ini').write_bytes(b'[Map]')
    start = method('_on_start_game', protect_start=lambda name: lambda f: f,
                   QTimer=Mock(), validate_peer_routes=lambda *args: [])
    players = {pid: dict(name=pid, ready=True) for pid in ('host', 'guest')}
    window = Mock(realpath=str(tmp_path), _is_host=True, _room_game_status='waiting',
                  _room_players=players, _room_ping_results={'guest': 10},
                  _my_player_id='host', _filtered_room_maps=[{'section': 'test'}],
                  _option_checks={}, battle_modes={})
    window._room_map_list.currentRow.return_value = 0
    window._generate_multiplayer_spawn_ini.return_value = dict.fromkeys(players, '[Settings]')
    start(window, save_name='SAVEGAME.NET')
    window._pick_room_random_map.assert_not_called()
    window._generate_multiplayer_spawn_ini.assert_called_once_with(
        {'section': 'test'}, save_name='SAVEGAME.NET')
    assert window._pending_game_players == {'guest'}
    window._launch_host_game.assert_not_called()
