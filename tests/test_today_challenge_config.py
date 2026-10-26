from launcher_lib.core.today_challenge import build_today_challenge_config


def test_today_challenge_selects_random_two_player_map_and_fixes_spawn_positions():
    maps = [
        {'section': 'small', 'name': 'Small', 'minplayers': 2, 'maxplayers': 2,
         'gamemodes': ['standard']},
        {'section': 'large', 'name': 'Large', 'minplayers': 2, 'maxplayers': 8,
         'gamemodes': ['standard']},
        {'section': 'other', 'name': 'Other', 'minplayers': 2, 'maxplayers': 2,
         'gamemodes': ['freeforall']},
    ]
    modes = {'9': {'display_name': '作战 困难', 'map_mode': 'standard',
                   'ini_file': 'mpbattlehard.ini'}}

    config = build_today_challenge_config(
        maps, modes, '挑战国家', mode_id='9',
        random_choice=lambda choices: choices[0])

    assert config['map_section'] == 'small'
    assert config['map_name'] == 'Small'
    assert config['map_maxplayers'] == 2
    assert config['mode_id'] == '9'
    assert config['mode_ini_file'] == 'mpbattlehard.ini'
    assert config['player']['country'] == '挑战国家'
    assert config['player']['position'] == '1'
    assert config['ai_count'] == 1
    assert config['ai_configs'][0]['position'] == '2'
    assert config['ai_configs'][0]['difficulty'] == '4'


def test_today_challenge_returns_none_without_compatible_map():
    maps = [{'section': 'large', 'name': 'Large', 'minplayers': 2,
             'maxplayers': 8, 'gamemodes': ['standard']}]
    modes = {'9': {'display_name': '作战 困难', 'map_mode': 'standard'}}
    assert build_today_challenge_config(maps, modes, country_name='挑战国家') is None
