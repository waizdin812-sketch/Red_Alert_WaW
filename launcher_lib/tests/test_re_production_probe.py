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
    subprocess.run([node,str(Path(__file__).with_name('re_event_storage_behavior.cjs'))],check=True)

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
    experimental=production_configuration(root/'gamemd.exe',queue_transfers=True)
    assert len(experimental['inputQueueTransfers'])==2
    assert len(experimental['productionAuditSites'])==len(c['productionAuditSites'])+3

def test_room_capture_configuration_includes_retained_production_probes():
    from tools.record_re_flight import capture_configuration
    root=Path(__file__).resolve().parents[1]
    if not (root/'gamemd.exe').exists():pytest.skip('Local audited binary not present')
    c=capture_configuration(root/'gamemd.exe',retain_hooks_on_stop=True)
    assert c['retainHooksOnFailure'] is True
    assert len(c['productionFunctions'])==8
    assert len(c['productionPoints'])==9
    assert len(c['inputQueueFunctions'])==1
    assert len(c['inputQueueTransfers'])==1
    assert c['inputQueueTransfers'][0]['va']==0x64b9b3
    assert c['inputQueueTransferStatus']['enabled'] is True
    assert c['inputQueueTransferStatus']['extra_legacy_path_enabled'] is False
    assert not {0x649dfb,0x649f4a,0x649f63}&{s['va'] for s in c['sites']}
    assert len(c['productionWrites'])==9
    assert len(c['productionLifetimes'])==3
    assert all(site in {s['va'] for s in c['sites']} for site in
               (0x4c9c70,0x4c9ff0,0x4ca1a0,0x4ca5a0,0x4ca620,
                0xc4b000,0xc4b094,0x4fb650,0x6ab204,0x6ab236,0x6ab28f,0x6ab773,0x6ab7cc,0x6521c0,0x6521c9))

def test_hook_manifest_distinguishes_installation_from_path_execution():
    from tools.record_re_flight import capture_configuration, hook_installation_manifest
    root=Path(__file__).resolve().parents[1]
    if not (root/'gamemd.exe').exists():pytest.skip('Local audited binary not present')
    c=capture_configuration(root/'gamemd.exe',retain_hooks_on_stop=True)
    result=hook_installation_manifest(c,{'installed_hook_count':101,'frame':1})
    assert result['status']=='all-hooks-attached'
    assert result['installed_hook_count']==101
    assert len(result['production']['functions'])==8
    assert len(result['production']['points'])==9
    assert result['input_queue_functions']==[dict(name='general-event-enqueue',va='0x6521c0')]
    assert len(result['production']['write_pairs'])==9
    assert len(result['production']['lifetimes'])==3
    assert 'event rows are required' in result['production']['scope']
    assert hook_installation_manifest(c,{'frame':1})['status']=='unconfirmed'
