"""Correlate retained spawn settings with observed RNG initializer arguments."""
from __future__ import annotations

import configparser
import hashlib
from pathlib import Path


def seed_artifact_evidence(paths, metas, boundary):
    if not boundary or not boundary.get('seed_input_boundary'):
        return None
    expected = boundary['seed_input_boundary']['seeds']
    rows = []
    for path, meta, observed in zip(paths, metas, expected):
        entry = {'client': meta['client_id'], 'observed_initializer_seed': observed,
                 'status': 'unavailable'}
        artifact = next((a for a in meta.get('artifacts', [])
                         if a.get('name') == 'spawn.ini'), None)
        file = Path(path) / 'artifacts' / 'spawn.ini'
        if artifact is None or not file.is_file():
            entry['reason'] = 'No retained spawn.ini and manifest entry'
        else:
            raw = file.read_bytes()
            digest = hashlib.sha256(raw).hexdigest()
            entry['sha256'] = digest
            if (digest != artifact.get('sha256') or len(raw) != artifact.get('size')
                    or artifact.get('stable_during_read') is not True):
                entry.update(status='untrusted', reason='Artifact hash, size, or stable-read check failed')
            else:
                parser = configparser.ConfigParser(interpolation=None, strict=True)
                try:
                    parser.read_string(raw.decode('utf-8-sig'))
                    value = parser.getint('Settings', 'Seed')
                    if not 0 <= value <= 0xffffffff:
                        raise ValueError('Seed outside unsigned 32-bit range')
                except (UnicodeError, configparser.Error, ValueError) as exc:
                    entry.update(status='unreadable', reason=str(exc))
                else:
                    entry['settings_seed'] = value
                    entry['matches_initializer'] = value == observed
                    mtime = artifact.get('mtime_ns')
                    created = meta.get('created_time')
                    predates = (type(mtime) is int and type(created) in (int, float)
                                and mtime <= created * 1_000_000_000)
                    entry['predates_process'] = predates
                    entry['status'] = 'candidate-input' if predates else 'time-unverified'
        rows.append(entry)
    return {'clients': rows,
            'meaning': 'Retained files are end-of-capture copies. Matching values and prelaunch timestamps do not prove the game read those bytes; the controlled intervention is separate experiment evidence.'}
