"""Execute emitted PE code with API substitutes; this is not a game test."""
import json
from pathlib import Path
import subprocess
import sys
import pytest


@pytest.mark.parametrize('trigger',['report-entry','mismatch-selector'])
@pytest.mark.parametrize('guard',[False,True])
def test_candidate_exports_before_selected_diagnostic_path(tmp_path,trigger,guard):
    root=Path(__file__).resolve().parents[1]
    if not (root/'gamemd.exe').exists(): pytest.skip('Audited local EXE required')
    candidate=tmp_path/'candidate.exe'
    output=tmp_path/'result.json'
    subprocess.run([sys.executable,'tools/build_factory_ring_candidate.py',
        '--output',str(candidate),'--sync-dump','--sync-trigger',trigger,
        '--restart-exit','--constructor-exit']+(['--guard-null-diagnostic'] if guard else []),
        cwd=root,check=True,capture_output=True,text=True)
    if guard and trigger=='mismatch-selector':
        subprocess.run([sys.executable,'tools/audit_factory_recording_guard.py',str(candidate),
            '--output',str(tmp_path/'guard.json')],cwd=root,check=True,capture_output=True,text=True)
        subprocess.run([sys.executable,'tools/audit_factory_guard_full_crc.py',str(candidate),
            '--output',str(tmp_path/'full-crc.json')],cwd=root,check=True,capture_output=True,text=True)
    subprocess.run([sys.executable,'tools/probe_factory_sync_candidate.py',
        str(candidate),'--output',str(output)],cwd=root,check=True,capture_output=True,text=True)
    result=json.loads(output.read_text())
    assert result['trigger']==trigger
    assert len(result['cases'])==(12 if trigger=='mismatch-selector' else 4)
    if trigger=='mismatch-selector':
        assert {c['target'] for c in result['cases']}=={'0x64cca3','0x64cc6a'}
    assert all(c['bytes_exported']>0 for c in result['cases']
               if c['mode'] in ('success','partial'))
