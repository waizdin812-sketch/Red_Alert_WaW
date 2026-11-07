from types import SimpleNamespace
import pytest
from tools import test_re_probe_game as harness


def clone(tmp_path,monkeypatch,extra=''):
    source=tmp_path/'source';source.mkdir()
    dest=tmp_path/'isolated';dest.mkdir()
    (dest/'gamemd.exe').write_bytes(b'fixture')
    (dest/'spawnmap.ini').write_bytes(b'map')
    (dest/'spawn.ini').write_text('[Settings]\nPlayerCount=1\nScenario=spawnmap.ini\n'+extra,encoding='utf-8')
    monkeypatch.setattr(harness,'audit',lambda p: {})
    monkeypatch.setattr(harness.psutil,'process_iter',lambda fields: [])
    return source,dest


def test_reuse_rejects_source_or_nested_directory(tmp_path):
    nested=tmp_path/'nested';nested.mkdir()
    for dest in (tmp_path,nested):
        with pytest.raises(ValueError,match='separate'): harness.validate_reuse(tmp_path,dest)


def test_reuse_accepts_existing_isolated_single_client(tmp_path,monkeypatch):
    source,dest=clone(tmp_path,monkeypatch)
    assert harness.validate_reuse(source,dest)['reused']


def test_reuse_rejects_remote_config(tmp_path,monkeypatch):
    source,dest=clone(tmp_path,monkeypatch,'[Other1]\nIp=127.0.0.1\n')
    with pytest.raises(ValueError,match='without remote'): harness.validate_reuse(source,dest)


def test_reuse_rejects_running_clone_process(tmp_path,monkeypatch):
    source,dest=clone(tmp_path,monkeypatch)
    monkeypatch.setattr(harness.psutil,'process_iter',lambda fields:[SimpleNamespace(info={'exe':str(dest/'gamemd.exe')})])
    with pytest.raises(RuntimeError,match='running process'): harness.validate_reuse(source,dest)
