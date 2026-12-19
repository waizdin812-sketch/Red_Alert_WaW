import json
from pathlib import Path
from types import SimpleNamespace
import threading

import pytest
from tools import record_re_flight as recorder
from tools.test_re_probe_game import set_ini_values,prepare
from tools.analyze_re_flight import analyze


def test_ini_changes_preserve_other_bytes_and_game_key_format(tmp_path):
    path=tmp_path/'settings.ini'
    path.write_bytes(b'[Settings]\r\nName=\xcc\xcc\r\nSeed=55 ; keep\r\nGameSpeed=0\r\n[Other]\r\nGameSpeed=9\r\n')
    set_ini_values(path,'Settings',{'GameSpeed':'4','AutoSaveInterval':'0'})
    assert path.read_bytes()==b'[Settings]\r\nName=\xcc\xcc\r\nSeed=55 ; keep\r\nGameSpeed=4\r\nAutoSaveInterval=0\r\n[Other]\r\nGameSpeed=9\r\n'


def test_remote_match_cannot_be_run_as_local_validation(tmp_path,monkeypatch):
    import tools.test_re_probe_game as game
    monkeypatch.setattr(game,'audit',lambda _:None)
    (tmp_path/'spawn.ini').write_text('[Settings]\nPlayerCount=2\nScenario=spawnmap.ini\n',encoding='utf-8')
    with pytest.raises(ValueError,match='one-human'): prepare(tmp_path,tmp_path/'clone')
    assert not (tmp_path/'clone').exists()


def test_ready_callback_runs_after_hooks_and_output_creation(tmp_path,monkeypatch):
    import sys
    exe=tmp_path/'gamemd.exe';exe.write_bytes(b'fixture')
    destination=tmp_path/'capture'
    calls=[];stop=threading.Event()
    modules=[dict(name='gamemd.exe',path=str(exe),base='0x400000',size=7)]
    empty=dict(rows=[],seq=0,dropped=0,errors=0,frozen=True,freeze_reason='manual')
    def start():
        calls.append('start')
        return dict(frame=0,modules=modules)
    def ready():
        assert (destination/'detail-segments').is_dir()
        assert (destination/'initialization.jsonl').is_file()
        assert json.loads((destination/'manifest.json').read_text())['status']=='recording'
        calls.append('ready');stop.set()
        return {'released':True}
    script=SimpleNamespace(on=lambda *a:None,load=lambda:None,
        exports_sync=SimpleNamespace(inspect=lambda:dict(modules=modules),start=start,
                                     drain=lambda:empty,stop=lambda:empty))
    session=SimpleNamespace(on=lambda *a:None,create_script=lambda _:script,detach=lambda:None)
    monkeypatch.setitem(sys.modules,'frida',SimpleNamespace(attach=lambda _:session))
    monkeypatch.setitem(sys.modules,'psutil',SimpleNamespace(Process=lambda _:SimpleNamespace(exe=lambda:str(exe),create_time=lambda:1)))
    monkeypatch.setattr(recorder,'audit',lambda _:None)
    monkeypatch.setattr(recorder,'configuration',lambda *a:{})
    result=recorder.record(1,'local','one',1,destination,stop_event=stop,on_ready=ready,local_validation=True)
    assert calls==['start','ready']
    assert result['capture_scope']=='local-validation' and result['participants']==1
    assert result['launch_gate']=={'released':True}
    assert result['status']=='stopped'


def test_local_validation_cannot_be_relabelled_by_comparing_directories(tmp_path):
    paths=[]
    for name in ('a','b'):
        path=tmp_path/name;path.mkdir();paths.append(path)
        (path/'manifest.json').write_text(json.dumps(dict(client_id=name,capture_scope='local-validation',rows=0,last_seq=0)))
        (path/'events.jsonl').write_text('')
    result=analyze(paths)
    assert result['coverage_issues']==['local validation recordings are not a multiplayer match']
    assert not result['root_cause_confirmed']


def test_selected_pid_reuse_rejected_before_audit(tmp_path,monkeypatch):
    import sys
    monkeypatch.setitem(sys.modules,'psutil',SimpleNamespace(Process=lambda _:SimpleNamespace(
        exe=lambda:str(tmp_path/'gamemd.exe'),create_time=lambda:200)))
    monkeypatch.setattr(recorder,'audit',lambda _:pytest.fail('identity must be checked first'))
    with pytest.raises(RuntimeError,match='identity changed'):
        recorder.record(12,'m','p',2,tmp_path/'capture',expected_create_time=100)
    assert not (tmp_path/'capture').exists()


def test_manifest_replace_retries_transient_windows_sharing(tmp_path,monkeypatch):
    original=Path.replace
    attempts=[]
    def replace(path,target):
        attempts.append(1)
        if len(attempts)<3:
            error=PermissionError('reader open');error.winerror=32;raise error
        return original(path,target)
    monkeypatch.setattr(Path,'replace',replace)
    monkeypatch.setattr(recorder.time,'sleep',lambda _:None)
    recorder.save_manifest(tmp_path,{'status':'stopped','rows':99})
    assert len(attempts)==3
    assert json.loads((tmp_path/'manifest.json').read_text())['rows']==99


def test_manifest_persistent_failure_keeps_previous_json(tmp_path,monkeypatch):
    old=tmp_path/'manifest.json';old.write_text('{"status":"recording"}')
    attempts=[]
    def replace(path,target):
        attempts.append(1)
        error=PermissionError('busy');error.winerror=5;raise error
    monkeypatch.setattr(Path,'replace',replace)
    monkeypatch.setattr(recorder.time,'sleep',lambda _:None)
    with pytest.raises(PermissionError): recorder.save_manifest(tmp_path,{'status':'stopped'})
    assert len(attempts)==8
    assert json.loads(old.read_text())=={'status':'recording'}


def test_manifest_other_oserror_is_not_silently_retried(tmp_path,monkeypatch):
    def replace(path,target): raise OSError('disk failure')
    monkeypatch.setattr(Path,'replace',replace)
    monkeypatch.setattr(recorder.time,'sleep',lambda _:pytest.fail('unexpected retry'))
    with pytest.raises(OSError,match='disk failure'): recorder.save_manifest(tmp_path,{})


def test_gate_requires_positive_native_release_acknowledgement():
    from tools.re_start_gate import StartGate
    gate=StartGate.__new__(StartGate)
    gate.handles=[10,11,12,13]
    calls=[]
    def wait(handle,timeout):
        calls.append((handle,timeout))
        return 0 if handle==12 else 258
    gate.api=SimpleNamespace(WaitForSingleObject=wait,SetEvent=lambda handle:handle==11)
    assert gate.release()=={'release_acknowledged':True,'timeout_observed':False}
    assert calls==[(13,0),(12,5000)]


def test_gate_expiration_is_not_reported_as_success():
    from tools.re_start_gate import StartGate
    gate=StartGate.__new__(StartGate);gate.handles=[10,11,12,13]
    gate.api=SimpleNamespace(WaitForSingleObject=lambda *args:0,
                            SetEvent=lambda _:pytest.fail('expired gate must not release'))
    with pytest.raises(RuntimeError,match='expired before'): gate.release()
    # Timeout racing the release must also fail if acknowledgement never arrives.
    results=iter([258,258,0])
    gate.api=SimpleNamespace(WaitForSingleObject=lambda *args:next(results),SetEvent=lambda _:True)
    with pytest.raises(RuntimeError,match='expired=True'): gate.release()


def test_capture_gate_build_excludes_local_pair_override(tmp_path,monkeypatch):
    import sys
    from tools import re_start_gate, audit_sync_binary

    root=tmp_path/'game';root.mkdir()
    output=tmp_path/'build'
    class Image:
        OPTIONAL_HEADER=SimpleNamespace(ImageBase=0x400000)
        def get_data(self,offset,size):
            assert offset==0x52BA60-0x400000
            return bytes.fromhex('b8302f0000')
        def close(self): pass
    monkeypatch.setitem(sys.modules,'pefile',SimpleNamespace(PE=lambda _:Image()))
    monkeypatch.setattr(audit_sync_binary,'audit',lambda _:None)
    calls=[]
    def compile_gate(command,**kwargs):
        calls.append((command,kwargs))
        return SimpleNamespace(returncode=0)
    monkeypatch.setattr(re_start_gate.subprocess,'run',compile_gate)
    path=re_start_gate.build_gate(root,capture_only=True,output_directory=output)
    script=(output/'build-re-gate.cmd').read_text(encoding='utf-8')
    assert path==output/'WawReCaptureGate.dll'
    assert '/DWAW_RE_CAPTURE_ONLY' in script
    assert 'WawReCaptureGate.dll' in script
    assert calls[0][1]['cwd']==output


def test_pair_endpoints_are_reciprocal_and_shared_match_inputs_agree(tmp_path):
    from configparser import ConfigParser
    from tools.test_re_probe_pair import pair_configs
    paths=[tmp_path/'a',tmp_path/'b']
    for path in paths: path.mkdir()
    pair_configs(paths,[23194,23195],54321)
    configs=[]
    for path in paths:
        config=ConfigParser();config.read(path/'spawn.ini',encoding='utf-8');configs.append(config)
    for i,config in enumerate(configs):
        assert config.get('Other1','Ip')=='127.0.0.1'
        assert config.get('Other1','Port')==configs[1-i].get('Settings','Port')
        assert config.getint('Settings','PlayerCount')==2
        for key in ('GameID','Seed','Scenario'):
            assert config.get('Settings',key)==configs[1-i].get('Settings',key)
        assert dict(config['SpawnLocations'])==dict(configs[1-i]['SpawnLocations'])
    assert configs[0].getboolean('Settings','Host')
    assert not configs[1].getboolean('Settings','Host')


def test_protocol_experiment_changes_only_protocol(tmp_path):
    from tools.test_re_probe_pair import pair_configs
    paths=[tmp_path/'a',tmp_path/'b']
    for path in paths:path.mkdir()
    pair_configs(paths,[23194,23195],54321,protocol=2)
    before=[(p/'spawn.ini').read_bytes() for p in paths]
    pair_configs(paths,[23194,23195],54321,protocol=0)
    assert [(p/'spawn.ini').read_bytes() for p in paths]==[b.replace(b'Protocol=2',b'Protocol=0',1) for b in before]


def test_seed_experiment_changes_only_selected_seed_field(tmp_path):
    from tools.test_re_probe_pair import pair_configs
    paths=[tmp_path/'a',tmp_path/'b']
    for path in paths: path.mkdir()
    pair_configs(paths,[23194,23195],54321)
    before=[(p/'spawn.ini').read_bytes() for p in paths]
    pair_configs(paths,[23194,23195],54321,seed_delta=1)
    after=[(p/'spawn.ini').read_bytes() for p in paths]
    assert before[0]==after[0]
    assert after[1]==before[1].replace(b'Seed=585333145',b'Seed=585333146',1)
