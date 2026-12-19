import random
from types import SimpleNamespace

from launcher_lib.core.mp_spawn_config import build_spawn_ini_contents
from test_multiplayer_paths import method


def test_smaller_map_clears_stale_positions_in_authoritative_configs():
    players = {
        'host': {'config': {'position': '1', 'team': 'A'}},
        'guest': {'config': {'position': '5', 'team': 'A'}},
    }
    ai = [{'position': '7', 'slot': '中等'}, {'position': '4', 'slot': '中等'}]
    window = SimpleNamespace(_room_players=players, _ai_slot_configs=ai)
    reset = method('_reset_out_of_range_room_positions')
    assert reset(window, 4)
    assert players['guest']['config'] == {'position': '随机', 'team': 'A'}
    assert players['host']['config']['position'] == '1'
    assert ai[0]['position'] == '随机'
    assert ai[1]['position'] == '4'
    contents = build_spawn_ini_contents(
        [dict(player_id=pid, name=pid, ip=f'10.0.0.{index}', **info)
         for index, (pid, info) in enumerate(players.items(), 1)],
        ai, {}, {str(i): i for i in range(8)}, {'map_maxplayers': 4},
        rng=random.Random(1))
    assert set(contents) == {'host', 'guest'}
    assert not reset(window, 4)


def test_late_client_update_cannot_restore_previous_map_position():
    window = SimpleNamespace(country_list=['随机'], _current_room_maxplayers=4)
    sanitize = method('_sanitize_player_config', color_mapping={}, color_list=[])
    result = sanitize(window, {'position': '5'})
    assert result['position'] == '随机'
    assert sanitize(window, {'position': '4'})['position'] == '4'


def test_larger_map_preserves_existing_legal_positions():
    window = SimpleNamespace(
        _room_players={'p': {'config': {'position': '5'}}},
        _ai_slot_configs=[{'position': '8'}])
    assert not method('_reset_out_of_range_room_positions')(window, 8)
    assert window._room_players['p']['config']['position'] == '5'
