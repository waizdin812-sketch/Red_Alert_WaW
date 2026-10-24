"""Process probes must not inspect every desktop process's threads."""
import ast
import logging
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

import psutil
import pytest

from launcher_lib.core import helpers
from launcher_lib.utils.jizhiduqu3 import GameMemoryReader


def test_probe_only_reads_details_of_matching_game(monkeypatch, tmp_path):
    unrelated = SimpleNamespace(info={'name': 'other.exe'})
    inaccessible = Mock(info={'name': 'gamemd.exe'})
    inaccessible.status.side_effect = psutil.AccessDenied(1)
    game = Mock(info={'name': 'GAMEMD.EXE'})
    game.status.return_value = psutil.STATUS_RUNNING
    game.cwd.return_value = str(tmp_path)

    def processes(attrs):
        assert attrs == ['name']
        return iter([unrelated, inaccessible, game])

    monkeypatch.setattr(helpers.psutil, 'process_iter', processes)
    assert helpers.is_game_process_running(game_root=str(tmp_path))
    game.exe.assert_not_called()
    game.cwd.assert_called_once()


@pytest.mark.parametrize('status', [psutil.STATUS_ZOMBIE, psutil.STATUS_STOPPED])
def test_probe_rejects_dead_games(monkeypatch, status):
    game = Mock(info={'name': 'gamemd.exe'})
    game.status.return_value = status
    monkeypatch.setattr(helpers.psutil, 'process_iter', lambda attrs: iter([game]))
    assert not helpers.is_game_process_running()


def test_reader_attaches_by_pid_with_initialized_pymem(monkeypatch):
    import pymem
    game = Mock(info={'pid': 42, 'name': 'GAMEMD.EXE'})
    game.status.return_value = psutil.STATUS_RUNNING

    def processes(attrs):
        assert attrs == ['pid', 'name']
        return iter([SimpleNamespace(info={'pid': 1, 'name': 'other.exe'}), game])

    monkeypatch.setattr(psutil, 'process_iter', processes)
    constructor = Mock(return_value=Mock(process_id=42))
    monkeypatch.setattr(pymem, 'Pymem', constructor)
    reader = GameMemoryReader()
    constructor.assert_called_once_with()
    reader.pm.open_process_from_id.assert_called_once_with(42)


def test_detector_reattaches_when_game_starts_after_reader_creation():
    source = Path(__file__).resolve().parents[1] / 'launcher_lib/core/threads.py'
    tree = ast.parse(source.read_text(encoding='utf-8'))
    cls = next(n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == 'GameDetectThread')
    run = next(n for n in cls.body if isinstance(n, ast.FunctionDef) and n.name == 'run')
    reader = Mock()
    reader._check_pid.side_effect = [False, True, True]
    detector = SimpleNamespace(gamemory_reader=reader, name_mapping={}, running=True,
                               _one_shot=False, multiplayer=True, check_per_time=0.5)

    def inspect_game():
        detector.running = False
        return False, None, None

    reader.is_really_in_game.side_effect = inspect_game
    reader.is_lan_game.return_value = False
    namespace = dict(log_info=Mock(), log_error=Mock(), logging=logging,
                     helpers=SimpleNamespace(window=SimpleNamespace(
                         paths=SimpleNamespace(gamemd_exe='gamemd.exe', yuri_exe='YURI.exe'))),
                     is_game_process_running=Mock(return_value=True), time=Mock())
    exec(compile(ast.Module(body=[run], type_ignores=[]), str(source), 'exec'), namespace)
    namespace['run'](detector)
    reader._attach_process.assert_called_once()
    reader.is_really_in_game.assert_called_once()
