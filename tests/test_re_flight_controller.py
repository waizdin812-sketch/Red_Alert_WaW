"""Controller lifecycle tests with explicit RPC batches; no game attachment."""
import json
import hashlib
import sys
import threading
import pytest
from pathlib import Path
from types import SimpleNamespace

from tools import record_re_flight as recorder


def run_fake(tmp_path, monkeypatch, final_reason='manual', max_bytes=4096, teardown_observe=False,
             retain=False, fail_at=None, owner=None):
    exe=tmp_path/'gamemd.exe'
    exe.write_bytes(b'owned-test-fixture')
    calls=[]
    stop=threading.Event()
    modules=[dict(name='gamemd.exe',path=str(exe),base='0x400000',size=4096)]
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
    monkeypatch.setattr(recorder.time,'sleep',lambda seconds:calls.append(('sleep',seconds)))
    monkeypatch.setitem(sys.modules,'frida',SimpleNamespace(attach=lambda pid:session))
    monkeypatch.setitem(sys.modules,'psutil',SimpleNamespace(Process=lambda pid:
        SimpleNamespace(exe=lambda:str(exe),create_time=lambda:123,is_running=lambda:False)))
    monkeypatch.setattr(recorder,'audit',lambda path:{})
    monkeypatch.setattr(recorder,'configuration',lambda *args:{})
    original_read=Path.read_bytes
    def observed_read(path):
        if path==exe: calls.append('hash')
        return original_read(path)
    monkeypatch.setattr(Path,'read_bytes',observed_read)
    output=tmp_path/'capture'
    result=recorder.record(42,'match','player',2,output,stop_event=stop,max_bytes=max_bytes,
                           local_validation=teardown_observe or retain,teardown_observe=teardown_observe,
                           retain_hooks_on_stop=retain,retained_hook_owner=owner)
    saved=json.loads((output/'manifest.json').read_text())
    assert saved==result
    assert hashlib.sha256((output/'probe.js').read_bytes()).hexdigest()==result['probe_source_sha256']
    assert hashlib.sha256((output/'probe-config.json').read_bytes()).hexdigest()==result['probe_config_sha256']
    assert calls.index('inspect')<calls.index('hash')<calls.index('start')<calls.index('drain')
    return result,output


@pytest.mark.parametrize('reason,limit,status', [('manual',4096,'stopped'),
    ('mismatch',4096,'mismatch-frozen'),('mismatch',1,'size-limit')])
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
        assert (owner.handles is not None)==(phase=='drain')
        assert (tmp_path/'syringe.log').exists()==(phase!='drain')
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


def test_size_limit_is_not_replaced_by_mismatch_status(tmp_path,monkeypatch):
    result,output=run_fake(tmp_path,monkeypatch,final_reason='mismatch',max_bytes=1)
    assert result['status']=='size-limit'
    assert result['rows']==0 and result['last_seq']==1
    assert (output/'events.jsonl').stat().st_size==0
