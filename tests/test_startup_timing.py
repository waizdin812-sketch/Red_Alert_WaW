import os
import sys

import pytest

import WAWlauncher
from launcher_lib.core.init_mixin import record_elapsed


class _FakeParent:
    def __init__(self, executable, started_at):
        self._executable = executable
        self._started_at = started_at

    def exe(self):
        return self._executable

    def create_time(self):
        return self._started_at


class _FakeProcess:
    def __init__(self, parent, started_at=105.0):
        self._parent = parent
        self._started_at = started_at

    def parent(self):
        return self._parent

    def create_time(self):
        return self._started_at


def test_frozen_parent_start_time_is_disabled_for_source_run(monkeypatch):
    monkeypatch.delattr(sys, 'frozen', raising=False)
    process = _FakeProcess(_FakeParent(sys.executable, 100.0))

    assert WAWlauncher._get_frozen_process_start_time(110.0, process) is None


def test_frozen_parent_start_time_accepts_same_executable(monkeypatch):
    monkeypatch.setattr(sys, 'frozen', True, raising=False)
    process = _FakeProcess(_FakeParent(sys.executable, 100.0))

    assert WAWlauncher._get_frozen_process_start_time(110.0, process) == 100.0


def test_frozen_process_start_time_uses_current_onedir_process(monkeypatch):
    monkeypatch.setattr(sys, 'frozen', True, raising=False)
    unrelated_executable = os.path.join(os.path.dirname(sys.executable), 'other.exe')
    process = _FakeProcess(_FakeParent(unrelated_executable, 100.0))

    assert WAWlauncher._get_frozen_process_start_time(110.0, process) == 105.0


def test_record_elapsed_returns_end_time_for_next_interval():
    timings = {}

    next_started_at = record_elapsed(timings, 'first', 10.0, ended_at=10.25)
    final_time = record_elapsed(timings, 'second', next_started_at, ended_at=10.40)

    assert timings['first'] == 0.25
    assert timings['second'] == pytest.approx(0.15)
    assert final_time == 10.40
