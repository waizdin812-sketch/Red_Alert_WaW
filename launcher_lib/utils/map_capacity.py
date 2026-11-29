"""Resolve built-in cooperative mission capacity from its scenario data."""

from functools import lru_cache
from pathlib import Path

from launcher_lib.utils.formats.ini import parse_ini


def cooperative_map_maxplayers(game_root, section_name, fallback):
    """Return a cooperative mission's actual MaxPlayer value when available."""
    root = Path(game_root or '.')
    map_name = str(section_name or '').strip()
    if not map_name:
        return fallback

    for scenario_path in (root / f'{map_name}.map',
                          root / 'maps' / f'{map_name}.map'):
        if scenario_path.is_file():
            try:
                return _scenario_maxplayers(scenario_path.read_bytes(), fallback)
            except OSError:
                continue

    archive_path = root / 'expandmd96.mix'
    try:
        stat = archive_path.stat()
    except OSError:
        return fallback
    return _mix_scenario_maxplayers(
        str(archive_path), stat.st_mtime_ns, stat.st_size,
        map_name.casefold() + '.map', fallback)


def _scenario_maxplayers(scenario_data, fallback):
    try:
        value = int(parse_ini(scenario_data).get('basic', {}).get('maxplayer', ''))
    except (TypeError, ValueError):
        return fallback
    return value if value > 0 else fallback


@lru_cache(maxsize=16)
def _mix_scenario_maxplayers(archive_path, modified_ns, archive_size,
                             map_filename, fallback):
    del modified_ns, archive_size
    try:
        from launcher_lib.utils.basereader import MixReader

        archive = MixReader(Path(archive_path).read_bytes())
        entry = archive.hash_map.get(archive.filename_to_key(map_filename))
        if entry is None:
            return fallback
        return _scenario_maxplayers(archive.read(entry), fallback)
    except (OSError, ValueError, KeyError):
        return fallback
