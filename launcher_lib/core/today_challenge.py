"""Configuration helpers for the home page's daily challenge."""

from launcher_lib.core.config import COUNTRY_FLAG_NAMES
from launcher_lib.core.mode_selection import find_default_battle_mode_id


def canonical_country_name(name, mapping=None):
    if mapping is None:
        from launcher_lib.core.config import PathConfig
        mapping = PathConfig().country_mapping
    if name in mapping:
        return name
    return next((current for current in mapping
                 if COUNTRY_FLAG_NAMES.get(current, current) == name), name)


def build_today_challenge_config(maps, battle_modes, country_name, mode_id=None,
                                random_choice=None, opponent_country=None):
    """Build a one-human, one-AI challenge on a random two-player map."""
    import random

    mode_id = mode_id or find_default_battle_mode_id(battle_modes)
    if mode_id is None:
        return None
    mode = battle_modes[mode_id]
    map_mode = mode.get('map_mode')
    candidates = []
    for entry in maps:
        try:
            min_players = int(entry.get('minplayers', entry.get('maxplayers', 8)))
            max_players = int(entry.get('maxplayers', 8))
        except (TypeError, ValueError):
            continue
        if min_players != 2 or max_players != 2:
            continue
        map_modes = entry.get('gamemodes', [])
        if map_mode and not any(
                value == map_mode or str(value).startswith(str(map_mode) + '_')
                for value in map_modes):
            continue
        candidates.append(entry)
    if not candidates:
        return None
    picked = (random_choice or random.choice)(candidates)
    return {
        'map_section': picked.get('section'),
        'map_name': picked.get('name', picked.get('section', '')),
        'map_maxplayers': picked.get('maxplayers', 2),
        'mode_id': str(mode_id),
        'mode_ini_file': mode.get('ini_file', ''),
        'player': {
            'name': 'Player', 'country': canonical_country_name(country_name), 'color': '随机',
            'team': '无', 'position': '1', 'is_spectator': False,
        },
        'ai_count': 1,
        'ai_configs': [{
            'country': canonical_country_name(opponent_country) if opponent_country else '随机', 'difficulty': '4', 'color': '随机',
            'team': '无', 'position': '2',
        }],
    }
