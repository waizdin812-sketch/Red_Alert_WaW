import json
from pathlib import Path

from tools.diagnose_mp_runtime import classify


def sample(game_id, key, ip, frame, hash_value='x'):
    return {'np2': {'raw_game_id': game_id, 'key': key, 'frame': frame,
                    'peers': [{'ip': ip, 'port': 1234, 'active': True}]},
            'files': [{'path': 'gamemd.exe', 'sha256': hash_value}]}


def test_classifies_id_mismatch():
    findings = classify(sample(1, '0x1', '10.0.0.2', 3), [],
                        sample(2, '0x2', '10.0.0.1', 3), [])
    assert any('GameID' in item for item in findings)


def test_classifies_matching_state_as_sync_candidate():
    findings = classify(sample(1, '0x1', '10.0.0.2', 3), [],
                        sample(1, '0x1', '10.0.0.2', 3), [])
    assert any('UDP' in item or 'sync' in item for item in findings)
