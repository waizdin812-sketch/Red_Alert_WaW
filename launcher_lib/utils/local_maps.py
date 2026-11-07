"""Helpers for maps supplied directly in the launcher installation directory."""

import os


def discover_local_yrm_maps(root):
    """Return local YRM map entries in a stable, UI-friendly format."""
    result = []
    try:
        names = sorted(os.listdir(root), key=str.casefold)
    except OSError:
        return result
    for name in names:
        if not name.casefold().endswith('.yrm'):
            continue
        path = os.path.join(root, name)
        if not os.path.isfile(path):
            continue
        section = os.path.splitext(name)[0]
        result.append({
            'name': f'{section}（自制地图）',
            'section': section,
            'gamemode': '*',
            'gamemodes': ['*'],
            'minplayers': 1,
            'maxplayers': 8,
            'is_local': True,
            'local_path': path,
        })
    return result


def read_local_map(entry):
    path = entry.get('local_path') if isinstance(entry, dict) else None
    if not path:
        return None
    try:
        with open(path, 'rb') as stream:
            return stream.read()
    except OSError:
        return None
