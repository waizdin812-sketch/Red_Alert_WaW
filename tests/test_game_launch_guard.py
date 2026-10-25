import contextlib
import threading
from types import SimpleNamespace
from unittest.mock import Mock
import pytest
from launcher_lib.core import game_launch as launch


def test_duplicate_launch_blocked_until_injector_exits(monkeypatch, tmp_path):
    started = threading.Event()
    exit_process = threading.Event()
    released = threading.Event()
    @contextlib.contextmanager
    def guard(path):
        started.set()
        try:
            yield
        finally:
            released.set()
    process = Mock(pid=123)
    process.wait.side_effect = lambda: exit_process.wait(3)
    popen = Mock(return_value=process)
    monkeypatch.setattr(launch, 'patch_lock', guard)
    monkeypatch.setattr(launch.subprocess, 'Popen', popen)
    monkeypatch.setattr(launch, 'is_game_process_running', lambda **kw: False)
    try:
        assert launch.launch_syringe(str(tmp_path), 'command') is process
        with pytest.raises(RuntimeError):
            launch.launch_syringe(str(tmp_path), 'command')
        assert popen.call_count == 1
        assert started.is_set() and not released.is_set()
    finally:
        exit_process.set()
    assert released.wait(3)


def test_process_creation_error_releases_guard(monkeypatch, tmp_path):
    released = []
    @contextlib.contextmanager
    def guard(path):
        try:
            yield
        finally:
            released.append(True)
    monkeypatch.setattr(launch, 'patch_lock', guard)
    monkeypatch.setattr(launch, 'is_game_process_running', lambda **kw: False)
    monkeypatch.setattr(launch.subprocess, 'Popen', Mock(side_effect=OSError('busy')))
    with pytest.raises(OSError):
        launch.launch_syringe(str(tmp_path), 'command')
    assert released == [True]
    assert str(tmp_path).lower() not in launch._active


def test_running_game_is_never_launched_again(monkeypatch, tmp_path):
    monkeypatch.setattr(launch, 'is_game_process_running', lambda **kw: True)
    popen = Mock()
    monkeypatch.setattr(launch.subprocess, 'Popen', popen)
    with pytest.raises(RuntimeError):
        launch.launch_syringe(str(tmp_path), 'command')
    popen.assert_not_called()


def test_reentrant_click_is_ignored_and_button_restored(monkeypatch, tmp_path):
    monkeypatch.setattr(launch, 'is_game_process_running', lambda **kw: False)
    calls = []
    button = Mock()
    button.isEnabled.return_value = True
    button.text.return_value = '开始游戏'
    @launch.protect_start('start_btn')
    def start(owner):
        calls.append(True)
        assert owner._start_request_busy
        start(owner)
    owner = SimpleNamespace(realpath=str(tmp_path), start_btn=button)
    start(owner)
    assert calls == [True]
    assert not owner._start_request_busy
    assert button.setEnabled.call_args.args == (True,)
