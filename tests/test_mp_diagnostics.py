import json

from launcher_lib.core.mp_diagnostics import append_snapshot, runtime_snapshot


def test_runtime_snapshot_is_json_safe_and_records_files(tmp_path):
    exe = tmp_path / 'gamemd.exe'
    exe.write_bytes(b'test')
    row = runtime_snapshot(999999, str(tmp_path), '42', [str(exe)])
    assert row['game_id'] == '42'
    assert row['files'][0]['sha256']
    path = tmp_path / 'runtime.jsonl'
    append_snapshot(str(path), row)
    assert json.loads(path.read_text(encoding='utf-8'))['pid'] == 999999
