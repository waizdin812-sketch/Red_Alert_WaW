"""Publish validated per-player RE records without blocking the room UI."""
import hashlib
import os
from pathlib import Path
import re
import tempfile

from launcher_lib.tools.re_case_bundle import import_bundle


def archive_player_record(root, match_id, player_name, player_id, bundle):
    def safe(value):
        value = re.sub(r'[<>:"/\\|?*\x00-\x1f]', '_', str(value)).strip(' .')[:80]
        return value or 'player'

    # The identity suffix avoids collisions from duplicate/sanitized names,
    # Windows reserved names, and case-insensitive filesystems.
    identity = hashlib.sha256(str(player_id).encode('utf-8')).hexdigest()[:10]
    parent = Path(root) / safe(match_id)
    parent.mkdir(parents=True, exist_ok=True)
    output = parent / (safe(player_name) + '_' + identity)
    if output.exists():
        return output
    with tempfile.TemporaryDirectory(prefix='.import-', dir=parent) as temporary:
        staged = Path(temporary) / 'bundle'
        import_bundle(bundle, staged)
        clients = list((staged / 'clients').iterdir())
        if len(clients) != 1 or clients[0].name != player_id:
            raise ValueError('RE archive player identity mismatch')
        os.replace(clients[0], output)
    return output
