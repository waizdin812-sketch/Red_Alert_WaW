import json
from pathlib import Path
import shutil
import subprocess
import pytest
from tools.re_capture_artifacts import baseline, append_final

def test_production_callbacks_with_mock_memory():
    node=shutil.which('node')
    if not node:pytest.skip('Node required for isolated callback test')
    subprocess.run([node,str(Path(__file__).with_name('re_production_probe_behavior.cjs'))],check=True)

def test_only_changed_postgame_artifacts_are_appended(tmp_path):
    root=tmp_path/'game';root.mkdir();capture=tmp_path/'capture';capture.mkdir()
    (capture/'manifest.json').write_text('{}')
    (root/'SYNC0.TXT').write_text('old report')
    before=baseline(root)
    (root/'except.txt').write_text('new IE')
    (root/'syringe.log').write_text('exception')
    append_final(root,capture,before)
    meta=json.loads((capture/'manifest.json').read_text())
    assert {r['name'] for r in meta['postgame_artifacts']}=={'except.txt','syringe.log'}
    assert not (capture/'postgame-artifacts/SYNC0.TXT').exists()

def test_production_windows_are_bound_to_audited_exe():
    from tools.re_production_probe import production_configuration
    root=Path(__file__).resolve().parents[1]
    if not (root/'gamemd.exe').exists():pytest.skip('Local audited binary not present')
    c=production_configuration(root/'gamemd.exe')
    assert len(c['productionFunctions'])==8
    assert all(len(s['bytes'])>=16 for s in c['productionAuditSites'])
    assert {s['name'] for s in c['productionPoints']} >= {'autoload-enter','autoload-exit','autoload-query'}
