from pathlib import Path
from types import SimpleNamespace
import pytest

from tools import re_capture_worker as worker


class FakeProcess:
    def __init__(self, info):
        self.info = info


def test_find_gamemd_requires_exact_game_directory(monkeypatch, tmp_path):
    root = tmp_path / "game"
    other = tmp_path / "other"
    root.mkdir()
    other.mkdir()
    monkeypatch.setattr(worker.psutil, "process_iter", lambda fields: iter([
        FakeProcess({"name": "gamemd.exe", "pid": 1,
                     "exe": str(other / "gamemd.exe")}),
        FakeProcess({"name": "gamemd.exe", "pid": 2,
                     "exe": str(root / "gamemd.exe")}),
    ]))
    process = worker.find_gamemd(Path(root))
    assert process.info["pid"] == 2


def test_run_times_out_without_starting_recorder(monkeypatch, tmp_path):
    monkeypatch.setattr(worker, "find_gamemd", lambda root, **kwargs: None)
    monkeypatch.setattr(worker.time, "monotonic", iter([0.0, 2.0]).__next__)
    monkeypatch.setattr(worker.time, "sleep", lambda value: None)
    try:
        worker.run(tmp_path, "match", "client", 2, tmp_path / "out", timeout=1)
    except TimeoutError as exc:
        assert "gamemd.exe" in str(exc)
    else:
        raise AssertionError("run must time out when no game process appears")


def test_existing_game_is_not_relabelled_as_new_match(monkeypatch,tmp_path):
    monkeypatch.setattr(worker,'find_gamemd',lambda root,**kwargs:object())
    monkeypatch.setattr(worker,'record',lambda *a,**k:pytest.fail('must not attach'))
    with pytest.raises(RuntimeError,match='already running'):
        worker.run(tmp_path,'new-match','client',2,tmp_path/'out')


def test_new_process_creation_time_is_forwarded(monkeypatch,tmp_path):
    proc=SimpleNamespace(pid=27,create_time=lambda:100.5)
    seen=[]
    def find(root,**kwargs):
        seen.append(kwargs)
        return proc if kwargs else None
    monkeypatch.setattr(worker,'find_gamemd',find)
    monkeypatch.setattr(worker.time,'time',lambda:100.0)
    calls=[]
    monkeypatch.setattr(worker,'record',lambda *a,**k:calls.append((a,k)) or {'status':'stopped'})
    assert worker.run(tmp_path,'m','p',2,tmp_path/'out')['status']=='stopped'
    assert seen==[{}, {'created_after':100.0}]
    assert calls[0][0][0]==27
    assert calls[0][1]=={'expected_create_time':100.5}


def test_explicit_process_must_match_game_directory(monkeypatch,tmp_path):
    proc=SimpleNamespace(exe=lambda:str(tmp_path/'other'/'gamemd.exe'))
    monkeypatch.setattr(worker.psutil,'Process',lambda pid:proc)
    with pytest.raises(ValueError,match='outside'):
        worker.run(tmp_path,'m','p',2,tmp_path/'out',pid=27,created_time=100.5)


def test_damage_option_forwarded_for_explicit_launcher_process(monkeypatch,tmp_path):
    proc=SimpleNamespace(exe=lambda:str(tmp_path/'gamemd.exe'))
    monkeypatch.setattr(worker.psutil,'Process',lambda pid:proc)
    calls=[]
    monkeypatch.setattr(worker,'record',lambda *a,**k:calls.append(k) or {'status':'stopped'})
    worker.run(tmp_path,'m','p',2,tmp_path/'out',pid=27,created_time=100.5,damage=True)
    assert calls==[{'expected_create_time':100.5,'damage':True}]


@pytest.mark.parametrize('timeout',[0,-1,float('nan'),float('inf')])
def test_invalid_wait_rejected(tmp_path,timeout):
    with pytest.raises(ValueError,match='finite positive'):
        worker.run(tmp_path,'m','p',2,tmp_path/'out',timeout=timeout)
