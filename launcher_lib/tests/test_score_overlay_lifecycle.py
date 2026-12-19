"""Owned score helpers must not survive launcher shutdown."""
import ast
import logging
from pathlib import Path
import subprocess
import sys
from types import SimpleNamespace
from unittest.mock import Mock

import pytest
from launcher_lib.core.helper_process import LauncherWatchdog

ROOT = Path(__file__).resolve().parents[1]


def stop_method():
    source = ROOT / 'launcher_lib/core/game_mixin.py'
    tree = ast.parse(source.read_text(encoding='utf-8'))
    method = next(n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef)
                  and n.name == '_stop_score_breakdown_overlay')
    namespace = dict(subprocess=subprocess, logging=logging)
    exec(compile(ast.Module(body=[method], type_ignores=[]), str(source), 'exec'), namespace)
    return namespace[method.name]


@pytest.mark.parametrize('timeout', [False, True])
def test_shutdown_reaps_owned_process_and_is_repeatable(timeout):
    child = Mock()
    child.poll.return_value = None
    if timeout:
        child.wait.side_effect = [subprocess.TimeoutExpired('overlay', 1), 0]
    window = SimpleNamespace(_score_overlay_process=child)
    stop = stop_method()
    stop(window)
    stop(window)
    child.terminate.assert_called_once()
    assert child.kill.call_count == int(timeout)
    assert window._score_overlay_process is None


def test_stop_really_terminates_child():
    child = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(60)'])
    try:
        window = SimpleNamespace(_score_overlay_process=child)
        stop_method()(window)
        assert child.poll() is not None
        assert window._score_overlay_process is None
    finally:
        if child.poll() is None:
            child.kill()
        child.wait(timeout=5)


def test_watchdog_detects_launcher_exit():
    child = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(60)'])
    try:
        watchdog = LauncherWatchdog(child.pid)
        assert watchdog.is_alive()
        child.terminate()
        child.wait(timeout=5)
        assert not watchdog.is_alive()
    finally:
        if child.poll() is None:
            child.kill()
        child.wait(timeout=5)


def test_watchdog_rejects_reused_pid():
    watchdog = LauncherWatchdog.__new__(LauncherWatchdog)
    watchdog.created_at = 123
    watchdog.process = Mock()
    watchdog.process.is_running.return_value = True
    watchdog.process.create_time.return_value = 456
    assert not watchdog.is_alive()


def test_close_cleanup_is_after_cancel_guard_before_secondary_windows():
    source = (ROOT / 'WAWlauncher.py').read_text(encoding='utf-8')
    close = source[source.index('    def closeEvent(self, event):'):]
    assert (close.index('if not self._game_update_closing_cleanup():')
            < close.index('self._stop_score_breakdown_overlay()')
            < close.index('self.update_window.close()'))
