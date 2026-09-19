import os
import sys

import WAWlauncher


class _FakeParent:
    def __init__(self, executable, started_at):
        self._executable = executable
        self._started_at = started_at

    def exe(self):
        return self._executable

    def create_time(self):
        return self._started_at


class _FakeProcess:
    def __init__(self, parent):
        self._parent = parent

    def parent(self):
        return self._parent


def test_frozen_parent_start_time_is_disabled_for_source_run(monkeypatch):
    monkeypatch.delattr(sys, 'frozen', raising=False)
    process = _FakeProcess(_FakeParent(sys.executable, 100.0))

    assert WAWlauncher._get_frozen_parent_start_time(110.0, process) is None


def test_frozen_parent_start_time_accepts_same_executable(monkeypatch):
    monkeypatch.setattr(sys, 'frozen', True, raising=False)
    process = _FakeProcess(_FakeParent(sys.executable, 100.0))

    assert WAWlauncher._get_frozen_parent_start_time(110.0, process) == 100.0


def test_frozen_parent_start_time_rejects_unrelated_parent(monkeypatch):
    monkeypatch.setattr(sys, 'frozen', True, raising=False)
    unrelated_executable = os.path.join(os.path.dirname(sys.executable), 'other.exe')
    process = _FakeProcess(_FakeParent(unrelated_executable, 100.0))

    assert WAWlauncher._get_frozen_parent_start_time(110.0, process) is None
