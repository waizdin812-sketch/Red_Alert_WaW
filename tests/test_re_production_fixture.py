from pathlib import Path
import shutil
import subprocess

import pytest


def test_fixture_callbacks_without_game():
    node=shutil.which('node')
    if not node:pytest.skip('Node required for fixture callback test')
    subprocess.run([node,str(Path(__file__).with_name('re_production_fixture_behavior.cjs'))],check=True)


def test_fixture_requires_exact_exe_and_role(tmp_path):
    from tools.re_production_fixture import configuration
    path=tmp_path/'gamemd.exe';path.write_bytes(b'not audited')
    with pytest.raises(ValueError,match='role'):configuration(path,'unknown')
    with pytest.raises(ValueError,match='exact'):configuration(path,'sender')


def test_sync_inventory_distinguishes_old_artifacts(tmp_path):
    from tools.test_re_probe_pair import sync_inventory,sync_changes
    old=tmp_path/'SYNC0.TXT';old.write_text('older run')
    before=sync_inventory(tmp_path)
    (tmp_path/'SYNC1.TXT').write_text('new run')
    changes={r['name']:r for r in sync_changes(before,sync_inventory(tmp_path))}
    assert changes['SYNC0.TXT']['changed_since_launch'] is False
    assert changes['SYNC1.TXT']['changed_since_launch'] is True
    old.write_text('modified current run')
    changes={r['name']:r for r in sync_changes(before,sync_inventory(tmp_path))}
    assert changes['SYNC0.TXT']['changed_since_launch'] is True
