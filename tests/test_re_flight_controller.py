"""Controller lifecycle tests with explicit RPC batches; no game attachment."""
import json
import hashlib
import sys
import threading
import shutil
import subprocess
import pytest
from pathlib import Path
from types import SimpleNamespace

from tools import record_re_flight as recorder


def test_mismatch_diagnostic_snapshot_preserves_primary_evidence():
    node=shutil.which('node')
    if not node: pytest.skip('Node required for isolated mismatch callbacks')
    subprocess.run([node,str(Path(__file__).with_name('re_flight_mismatch_behavior.cjs'))],check=True)


def test_partial_native_installation_retains_hooks_and_freezes():
    node=shutil.which('node')
    if not node: pytest.skip('Node required for isolated lifecycle callbacks')
    subprocess.run([node,str(Path(__file__).with_name('re_flight_lifecycle_behavior.cjs'))],check=True)


def run_fake(tmp_path, monkeypatch, final_reason='manual', max_bytes=4096, teardown_observe=False,
             retain=False, fail_at=None, owner=None,launcher=False,extra_modules=0):
    exe=tmp_path/'gamemd.exe'
    exe.write_bytes(b'owned-test-fixture')
    calls=[]
    stop=threading.Event()
    modules=[dict(name='gamemd.exe',path=str(exe),base='0x400000',size=4096)]
    for index in range(extra_modules):
        module_path=tmp_path/f'fixture{index}.dll'
        module_path.write_bytes(f'owned-module-{index}'.encode())
        modules.append(dict(name=module_path.name,path=str(module_path),
                            base=hex(0x500000+index*0x10000),size=4096))
    module_paths={Path(module['path']) for module in modules}
    def inspect():
        calls.append('inspect')
        return {'modules':modules}
    def start():
        calls.append('start')
        if fail_at=='start': raise RuntimeError('synthetic start failure')
        return {'frame':0,'modules':modules}
    def drain():
        calls.append('drain')
        if fail_at=='drain': raise RuntimeError('synthetic drain failure')
        stop.set()
        return dict(rows=[],seq=0,dropped=0,errors=0,frozen=False,freeze_reason=None)
    def finish():
        calls.append('stop')
        row={'seq':1,'kind':'mismatch' if final_reason=='mismatch' else 'crc','frame':1}
        return dict(rows=[row],seq=1,dropped=0,errors=0,frozen=True,freeze_reason=final_reason)
    def freeze():
        calls.append('freeze')
        if fail_at=='freeze': raise RuntimeError('synthetic freeze failure')
        if retain:
            return dict(rows=[{'seq':1,'kind':'crc','frame':1}],seq=1,dropped=0,errors=0,
                        frozen=True,freeze_reason=final_reason)
        return dict(rows=[],seq=0,dropped=0,errors=0,frozen=True,freeze_reason='manual')
    def detach():
        calls.append('detach')
        (tmp_path/'syringe.log').write_text('Exception (Code: synthetic-test)\n',encoding='utf-8')
    script=SimpleNamespace(on=lambda *args:None,load=lambda:None,
        exports_sync=SimpleNamespace(inspect=inspect,start=start,drain=drain,stop=finish,freeze=freeze))
    session=SimpleNamespace(on=lambda *args:None,create_script=lambda source:script,detach=detach)
    monkeypatch.setattr(recorder,'time',SimpleNamespace(sleep=lambda seconds:calls.append(('sleep',seconds)),
        time=recorder.time.time,monotonic=recorder.time.monotonic))
    monkeypatch.setitem(sys.modules,'frida',SimpleNamespace(attach=lambda pid:session))
    monkeypatch.setitem(sys.modules,'psutil',SimpleNamespace(Process=lambda pid:
        SimpleNamespace(exe=lambda:str(exe),create_time=lambda:123,is_running=lambda:False)))
    monkeypatch.setattr(recorder,'audit',lambda path:{})
    monkeypatch.setattr(recorder,'configuration',lambda *args:{})
    original_read=Path.read_bytes
    def observed_read(path):
        if path in module_paths: calls.append('hash')
        return original_read(path)
    monkeypatch.setattr(Path,'read_bytes',observed_read)
    output=tmp_path/'capture'
    result=recorder.record(42,'match','player',2,output,stop_event=stop,max_bytes=max_bytes,
                           local_validation=(teardown_observe or retain) and not launcher,teardown_observe=teardown_observe,
                           expected_create_time=123 if launcher else None,
                           retain_hooks_on_stop=retain,retained_hook_owner=owner)
    saved=json.loads((output/'manifest.json').read_text())
    assert saved==result
    assert hashlib.sha256((output/'probe.js').read_bytes()).hexdigest()==result['probe_source_sha256']
    assert hashlib.sha256((output/'probe-config.json').read_bytes()).hexdigest()==result['probe_config_sha256']
    assert calls.index('inspect')<calls.index('hash')<calls.index('start')<calls.index('drain')
    assert calls.count('start')==1
    assert calls[:calls.index('start')].count('hash')==len(modules)
    assert 'hash' not in calls[calls.index('start'):]
    return result,output


@pytest.mark.parametrize('reason,limit,status', [('manual',4096,'stopped'),
    ('mismatch',4096,'mismatch-frozen')])
def test_retained_capture_preserves_terminal_state(tmp_path,monkeypatch,reason,limit,status):
    owner=recorder.RetainedHookOwner()
    try:
        result,_=run_fake(tmp_path,monkeypatch,final_reason=reason,max_bytes=limit,retain=True,owner=owner)
        assert result['status']==status
        assert result['hooks_retained_for_owned_process_termination']
        assert owner.handles is not None
        assert not (tmp_path/'syringe.log').exists()
    finally:
        owner.release_after_exit()


@pytest.mark.parametrize('phase', ['start','drain','freeze'])
def test_retained_failure_is_not_suppressed(tmp_path,monkeypatch,phase):
    owner=recorder.RetainedHookOwner()
    try:
        with pytest.raises(RuntimeError,match='synthetic '+phase+' failure'):
            run_fake(tmp_path,monkeypatch,retain=True,fail_at=phase,owner=owner)
        saved=json.loads((tmp_path/'capture/manifest.json').read_text())
        assert saved['status']=='failed'
        assert owner.handles is not None
        assert not (tmp_path/'syringe.log').exists()
    finally:
        owner.release_after_exit()


def test_multiple_modules_are_hashed_before_single_probe_start(tmp_path,monkeypatch):
    owner=recorder.RetainedHookOwner()
    try:
        result,_=run_fake(tmp_path,monkeypatch,retain=True,owner=owner,
                          launcher=True,extra_modules=2)
        assert set(result['module_hashes'])=={'gamemd.exe','fixture0.dll','fixture1.dll'}
        assert all(result['module_hashes'].values())
        assert owner.handles is not None
    finally:
        owner.release_after_exit()


def test_owner_refuses_release_while_target_alive():
    owner=recorder.RetainedHookOwner()
    process=SimpleNamespace(is_running=lambda:True)
    session,script=object(),object()
    owner.retain(process,session,script,threading.Event())
    with pytest.raises(RuntimeError,match='alive'):
        owner.release_after_exit()
    assert owner.handles[1:3]==(session,script)
    assert owner in recorder._retained_hook_owners
    process.is_running=lambda:False
    owner.release_after_exit()
    assert owner.handles is None
    assert owner not in recorder._retained_hook_owners


@pytest.mark.parametrize('failed', [False,True])
def test_standalone_waits_for_target_exit_even_on_record_failure(monkeypatch,failed):
    running=[True]
    calls=[]
    process=SimpleNamespace(create_time=lambda:123,is_running=lambda:running[0])
    monkeypatch.setitem(sys.modules,'psutil',SimpleNamespace(Process=lambda pid:process))
    def capture(*args,**kwargs):
        assert kwargs['expected_create_time']==123
        assert kwargs['retain_hooks_on_stop'] is True
        owner=kwargs['retained_hook_owner']
        owner.retain(process,object(),object(),threading.Event())
        calls.append(owner)
        if failed: raise RuntimeError('synthetic capture failure')
        return {'status':'mismatch-frozen'}
    def sleep(seconds):
        assert calls[0].handles is not None
        calls.append('wait')
        if calls.count('wait')==1: raise KeyboardInterrupt()
        running[0]=False
    monkeypatch.setattr(recorder,'record',capture)
    monkeypatch.setattr(recorder,'time',SimpleNamespace(sleep=sleep))
    if failed:
        with pytest.raises(RuntimeError,match='synthetic capture failure'):
            recorder.record_until_exit(42,'m','p',2,Path('unused'))
    else:
        assert recorder.record_until_exit(42,'m','p',2,Path('unused'))['status']=='mismatch-frozen'
    assert calls[0].handles is None
    assert calls.count('wait')==2


def test_normal_launcher_retains_hooks_after_mismatch(tmp_path,monkeypatch):
    owner=recorder.RetainedHookOwner()
    try:
        result,_=run_fake(tmp_path,monkeypatch,final_reason='mismatch',retain=True,owner=owner,launcher=True)
        assert result['status']=='mismatch-frozen'
        assert owner.handles is not None
        assert not (tmp_path/'syringe.log').exists()
    finally:owner.release_after_exit()


def test_staged_teardown_keeps_phase_specific_exception_evidence(tmp_path,monkeypatch):
    result,_=run_fake(tmp_path,monkeypatch,teardown_observe=True)
    phases=result['lifecycle']
    assert [p['phase'] for p in phases]==['before-freeze-hooks-retained','after-freeze-hooks-retained',
        'before-probe-stop','after-probe-stop','before-session-detach','after-session-detach']
    assert all(not p.get('native_exceptions') for p in phases[:-1])
    assert phases[-1]['native_exceptions']==['Exception (Code: synthetic-test)']


def test_manual_freeze_is_not_a_mismatch(tmp_path,monkeypatch):
    result,output=run_fake(tmp_path,monkeypatch)
    assert result['status']=='stopped'
    assert result['rows']==1
    assert json.loads((output/'events.jsonl').read_text())['kind']=='crc'


def test_mismatch_in_final_batch_survives_stop_race(tmp_path,monkeypatch):
    result,_=run_fake(tmp_path,monkeypatch,final_reason='mismatch')
    assert result['status']=='mismatch-frozen'
    assert result['last_seq']==1


def test_invalid_rolling_budget_fails_explicitly(tmp_path,monkeypatch):
    with pytest.raises(ValueError,match='at least 4096'):
        run_fake(tmp_path,monkeypatch,final_reason='mismatch',max_bytes=1)
