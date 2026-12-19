import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from tools import re_capture_launch as capture


def test_gated_capture_launch_records_and_cleans_gate(tmp_path,monkeypatch):
    root=tmp_path/'game';root.mkdir()
    (root/'gamemd.exe').write_bytes(b'exe')
    monkeypatch.setattr(capture.psutil,'process_iter',lambda _:[])
    def build(_):
        output=tmp_path/'WawReCaptureGate.dll'
        output.write_bytes(b'capture-only-gate')
        return output
    monkeypatch.setattr(capture,'capture_gate_binary',build)
    calls=[]
    class Gate:
        token='a'*32
        def wait_ready(self): calls.append('ready')
        def release(self): calls.append('release');return {'release_acknowledged':True}
        def close(self): calls.append('close')
    monkeypatch.setattr(capture,'StartGate',Gate)
    game=SimpleNamespace(pid=42,create_time=lambda:1.0,is_running=lambda:False)
    monkeypatch.setattr(capture.CaptureLaunch,'_find_game',lambda self,process:game)
    def record(pid,match,client,participants,output,**kwargs):
        assert (pid,match,participants)==(42,'match-1',2)
        assert kwargs['expected_create_time']==1.0
        assert kwargs['retain_hooks_on_stop'] is True
        assert kwargs['retention_seconds']==300
        assert isinstance(kwargs['retained_hook_owner'],capture.RetainedHookOwner)
        assert calls==['ready']
        assert kwargs['on_ready']()['release_acknowledged']
        output.mkdir()
        (output/'manifest.json').write_text('{}')
        return {'status':'mismatch-frozen'}
    monkeypatch.setattr(capture,'record',record)
    monkeypatch.setattr(capture,'build_bundle',lambda inputs,output:output.write_bytes(b'zip'))
    session=capture.CaptureLaunch(root,'match-1','player-1',2)
    seen=[]
    process=SimpleNamespace(pid=11,wait=lambda:0)
    def launch(env,prepare,failed):
        prepare();seen.append(env)
        return process
    assert session.launch(launch) is process
    session.thread.join(3)
    assert not session.thread.is_alive()
    assert seen[0]['WAW_RE_GATE_TOKEN']=='a'*32
    assert session.bundle.read_bytes()==b'zip'
    assert not session.gate_file.exists()
    assert json.loads((session.directory/'result.json').read_text())['status']=='mismatch-frozen'
    assert calls==['ready','release','close']


def test_existing_gate_is_never_overwritten(tmp_path,monkeypatch):
    (tmp_path/'WawReCaptureGate.dll').write_bytes(b'user-file')
    class Gate:
        token='c'*32
        def close(self): pass
    monkeypatch.setattr(capture,'StartGate',Gate)
    session=capture.CaptureLaunch(tmp_path,'match','player',2)
    with pytest.raises(FileExistsError):
        session.launch(lambda env,prepare,failed:prepare())
    assert (tmp_path/'WawReCaptureGate.dll').read_bytes()==b'user-file'


def test_recorder_failure_preserves_partial_bundle_after_game_exit(tmp_path,monkeypatch):
    session=capture.CaptureLaunch(tmp_path,'match','player',2)
    session.directory.mkdir(parents=True)
    calls=[]
    session.gate=SimpleNamespace(wait_ready=lambda:None,release=lambda:calls.append('release'),
                                 close=lambda:calls.append('close'))
    running=iter([True,False,False])
    game=SimpleNamespace(pid=42,create_time=lambda:1.0,is_running=lambda:next(running))
    monkeypatch.setattr(session,'_find_game',lambda _:game)
    # Replacing time.sleep on the shared stdlib module also affects unrelated
    # background threads, which can append after gate.close during the suite.
    monkeypatch.setattr(capture,'time',SimpleNamespace(sleep=lambda _:calls.append('wait-exit'),
                                                     monotonic=capture.time.monotonic))
    def failed_record(*args,**kwargs):
        session.capture.mkdir()
        (session.capture/'manifest.json').write_text(json.dumps(dict(
            client_id='player',match_id='match',participants=2,status='failed')))
        (session.capture/'events.jsonl').write_text('')
        raise RuntimeError('drain failed')
    monkeypatch.setattr(capture,'record',failed_record)
    def bundle(inputs,output):
        assert 'wait-exit' in calls
        assert json.loads((session.capture/'manifest.json').read_text())['status']=='failed'
        output.write_bytes(b'partial')
    monkeypatch.setattr(capture,'build_bundle',bundle)
    session._capture(SimpleNamespace(wait=lambda:None))
    result=json.loads((session.directory/'result.json').read_text())
    assert result['status']=='failed' and result['error']=='drain failed'
    assert session.bundle.read_bytes()==b'partial'
    assert calls[-1]=='close'


def test_failed_launch_records_error_and_removes_owned_gate(tmp_path,monkeypatch):
    root=tmp_path/'game';root.mkdir()
    binary=tmp_path/'source-gate.dll';binary.write_bytes(b'gate')
    monkeypatch.setattr(capture,'capture_gate_binary',lambda _:binary)
    class Gate:
        token='b'*32
        def close(self): pass
    monkeypatch.setattr(capture,'StartGate',Gate)
    session=capture.CaptureLaunch(root,'match','player',2)
    with pytest.raises(OSError,match='syringe failed'):
        session.launch(lambda env,prepare,failed:(prepare(),
            (_ for _ in ()).throw(OSError('syringe failed'))))
    assert not session.gate_file.exists()
    result=json.loads((session.directory/'result.json').read_text())
    assert result['status']=='launch-failed'
    assert 'syringe failed' in result['error']
