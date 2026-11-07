"""Match battle statistics without treating display names as unique IDs."""
from collections import Counter


def is_participant(record):
    if record.get('is_spectator'):
        return False
    if str(record.get('country', '')).casefold() in ('civilian', 'neutral', 'special'):
        return False
    return bool(record.get('is_current_player_controlled') or record.get('is_human')
                or str(record.get('player_type', '')).strip().casefold() in ('computer', '<human player>'))


def settlement_by_player(data):
    """Return address-keyed, unambiguous settlement rows only.

    Legacy records may already have lost duplicate names; never guess by row
    order or country, neither of which identifies a settlement player.
    """
    records = data.get('player_records') or {}
    counts = Counter(r.get('player_name') for r in records.values() if isinstance(r, dict))
    candidates = {}
    for key, stats in (data.get('gameover_player_info') or {}).items():
        if isinstance(stats, dict):
            candidates.setdefault(stats.get('player_name', key), []).append(stats)
    result = {}
    for key, record in records.items():
        name = record.get('player_name') if isinstance(record, dict) else None
        matches = candidates.get(name, [])
        if name and counts[name] == 1 and len(matches) == 1:
            result[key] = matches[0]
    return result


def local_player_score(data):
    records = data.get('player_records') or {}
    matched = settlement_by_player(data)
    for key, record in records.items():
        if not record.get('is_current_player_controlled'):
            continue
        score = matched.get(key, {}).get('score')
        if score is not None:
            return score
        trend = record.get('score_trend') or []
        if trend:
            return trend[-1][1]
    trend = data.get('score_trend') or []
    if trend:
        return trend[-1][1]
    # Old single-player records lack identity metadata. Only a sole row is safe.
    stats = data.get('gameover_player_info') or {}
    if not records and len(stats) == 1:
        return next(iter(stats.values())).get('score', 0)
    return 0


def format_score(value):
    return '—' if value is None else f'{value:,}'
