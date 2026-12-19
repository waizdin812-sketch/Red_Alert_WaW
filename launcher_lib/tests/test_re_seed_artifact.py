import hashlib

from tools.re_seed_artifact import seed_artifact_evidence


def test_seed_artifact_requires_hash_and_prelaunch_time(tmp_path):
    capture = tmp_path / 'client0'
    artifacts = capture / 'artifacts'
    artifacts.mkdir(parents=True)
    raw = b'[Settings]\nSeed=585333145\n'
    (artifacts / 'spawn.ini').write_bytes(raw)
    meta = {'client_id': 'client0', 'created_time': 100,
            'artifacts': [{'name': 'spawn.ini', 'sha256': hashlib.sha256(raw).hexdigest(),
                           'size': len(raw), 'mtime_ns': 99_000_000_000,
                           'stable_during_read': True}]}
    boundary = {'seed_input_boundary': {'seeds': [585333145]}}
    row = seed_artifact_evidence([capture], [meta], boundary)['clients'][0]
    assert row['status'] == 'candidate-input'
    assert row['matches_initializer'] and row['predates_process']
    (artifacts / 'spawn.ini').write_bytes(b'[Settings]\nSeed=42\n')
    row = seed_artifact_evidence([capture], [meta], boundary)['clients'][0]
    assert row['status'] == 'untrusted'
    assert 'settings_seed' not in row


def test_seed_artifact_does_not_promote_postlaunch_file(tmp_path):
    capture = tmp_path / 'client0'
    artifacts = capture / 'artifacts'
    artifacts.mkdir(parents=True)
    raw = b'[Settings]\nSeed=585333145\n'
    (artifacts / 'spawn.ini').write_bytes(raw)
    meta = {'client_id': 'client0', 'created_time': 100,
            'artifacts': [{'name': 'spawn.ini', 'sha256': hashlib.sha256(raw).hexdigest(),
                           'size': len(raw), 'mtime_ns': 101_000_000_000,
                           'stable_during_read': True}]}
    boundary = {'seed_input_boundary': {'seeds': [585333145]}}
    row = seed_artifact_evidence([capture], [meta], boundary)['clients'][0]
    assert row['matches_initializer']
    assert row['status'] == 'time-unverified'
