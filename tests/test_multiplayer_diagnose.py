"""Exercise watcher lifecycle without accessing a real Windows process."""
import importlib.util
from pathlib import Path
from types import SimpleNamespace
import threading

import pytest

spec = importlib.util.spec_from_file_location(
    'multiplayer_diagnose', Path(__file__).resolve().parents[1] / 'tools/multiplayer_diagnose.py')
diagnose = importlib.util.module_from_spec(spec)
spec.loader.exec_module(diagnose)


@pytest.mark.parametrize('error_code', [24, 87, 299, 1168])
def test_watch_retries_transient_module_snapshot_then_records_exit(monkeypatch, error_code):
    events = []
    closed = []
    class Reader:
        handle = None
        attempts = 0
        checks = 0
        def __init__(self):
            self.k = SimpleNamespace(
                OpenProcess=lambda *args: 123,
                CloseHandle=lambda handle: closed.append(handle),
                GetExitCodeProcess=self.exit_code)
        def entries(self, pid=None):
            if pid is None:
                return iter([SimpleNamespace(pid=42, name='gamemd.exe')])
            self.attempts += 1
            if self.attempts == 1:
                error = OSError('process/module snapshot changed during startup')
                error.winerror = error_code
                raise error
            return iter([
                SimpleNamespace(name='gamemd.exe', base=0x400000, path='gamemd.exe'),
                SimpleNamespace(name='CnCNet-Spawner-NP2.dll', base=0x10000000,
                                path='CnCNet-Spawner-NP2.dll')])
        def exit_code(self, handle, result):
            self.checks += 1
            result._obj.value = 259 if self.checks == 1 else 0xC0000005
            return True
    monkeypatch.setattr(diagnose.sys, 'platform', 'win32')
    monkeypatch.setattr(diagnose, 'WindowsReader', Reader)
    monkeypatch.setattr(diagnose, 'sha256', lambda path: diagnose.NP2_SHA256)
    monkeypatch.setattr(diagnose, 'sample', lambda *args: {'frame': 10})
    monkeypatch.setattr(diagnose.time, 'sleep', lambda seconds: None)
    args = SimpleNamespace(seconds=10, interval=0.01, exe='gamemd.exe')
    diagnose.watch(args, lambda event, **fields: events.append((event, fields)))
    assert [event for event, _ in events] == [
        'game_detected', 'attach_retry', 'attached', 'sample', 'process_exit']
    assert events[1][1]['winerror'] == error_code
    assert events[-1][1]['exit_code'] == '0xc0000005'
    assert closed == [123]


def test_watch_does_not_hide_access_denied(monkeypatch):
    class Reader:
        handle = None
        def entries(self, pid=None):
            error = OSError('access denied')
            error.winerror = 5
            raise error
    monkeypatch.setattr(diagnose.sys, 'platform', 'win32')
    monkeypatch.setattr(diagnose, 'WindowsReader', Reader)
    args = SimpleNamespace(seconds=10, interval=0.01, exe='gamemd.exe')
    with pytest.raises(OSError, match='access denied'):
        diagnose.watch(args, lambda *args, **kwargs: None)


def test_watch_honors_stop_event(monkeypatch):
    events = []
    monkeypatch.setattr(diagnose.sys, 'platform', 'win32')
    monkeypatch.setattr(diagnose, 'WindowsReader', lambda: SimpleNamespace(handle=None))
    args = SimpleNamespace(seconds=None, interval=0.01, exe='gamemd.exe',
                           stop_event=threading.Event())
    args.stop_event.set()
    diagnose.watch(args, lambda event, **fields: events.append(event))
    assert events == ['watch_stop_requested']
