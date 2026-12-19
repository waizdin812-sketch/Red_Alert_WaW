"""Frozen helpers must never enter launcher startup or truncate its log."""
from pathlib import Path
import subprocess
import sys
from types import SimpleNamespace

from launcher_lib.core import helper_process as helper


def test_source_overlay_uses_python_module(monkeypatch):
    monkeypatch.setattr(sys, 'frozen', False, raising=False)
    assert helper.score_overlay_command() == [
        sys.executable, '-m', 'launcher_lib.utils.score_breakdown_overlayc']


def test_frozen_overlay_uses_explicit_role(monkeypatch):
    monkeypatch.setattr(sys, 'frozen', True, raising=False)
    monkeypatch.setattr(sys, 'executable', r'C:\game folder\StartGame.exe')
    assert helper.score_overlay_command() == [sys.executable, '--waw-score-overlay']


def test_normal_invocation_does_not_enter_helper():
    assert helper.run_helper_mode(['StartGame.exe']) is None
    assert helper.run_helper_mode(['StartGame.exe', '--other']) is None


def test_helper_invokes_overlay_and_returns_status(monkeypatch):
    calls = []
    module = SimpleNamespace(main=lambda: calls.append(True) or 7)
    monkeypatch.setitem(sys.modules, 'launcher_lib.utils.score_breakdown_overlayc', module)
    assert helper.run_helper_mode(['StartGame.exe', '--waw-score-overlay']) == 7
    assert calls == [True]


def test_entrypoint_routes_before_logging_and_gui(tmp_path):
    root = Path(__file__).resolve().parents[1]
    log = tmp_path / '报错文档.txt'
    log.write_text('existing launcher log', encoding='utf-8')
    code = (
        'import sys, runpy; from types import SimpleNamespace; '
        f'sys.path.insert(0, {str(root)!r}); '
        "sys.modules['launcher_lib.utils.score_breakdown_overlayc'] = "
        "SimpleNamespace(main=lambda: print('overlay role only') or 0); "
        "sys.argv=['StartGame.exe', '--waw-score-overlay']; "
        f'runpy.run_path({str(root / "WAWlauncher.py")!r}, run_name="__main__")')
    result = subprocess.run([sys.executable, '-c', code], cwd=tmp_path,
                            capture_output=True, text=True, timeout=15)
    assert result.returncode == 0, result.stderr
    assert result.stdout.strip() == 'overlay role only'
    assert log.read_text(encoding='utf-8') == 'existing launcher log'
