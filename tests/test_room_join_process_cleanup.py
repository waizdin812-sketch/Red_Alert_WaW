from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from launcher_lib.utils import game_process as module
from test_multiplayer_paths import method
from PyQt5.QtCore import Qt


def game(path, pid=42):
    process = Mock(pid=pid, info={'name': 'gamemd.exe'})
    process.exe.return_value = str(path / 'gamemd.exe')
    process.status.return_value = 'running'
    return process


def test_join_cleans_local_game_and_verifies_exit(tmp_path, monkeypatch):
    process = game(tmp_path)
    monkeypatch.setattr(module.psutil, 'process_iter', Mock(side_effect=[[process], []]))
    wait = Mock(return_value=([process], []))
    monkeypatch.setattr(module.psutil, 'wait_procs', wait)
    assert module.prepare_game_processes_for_room_join(str(tmp_path)) == 1
    process.terminate.assert_called_once()
    process.kill.assert_not_called()
    wait.assert_called_once()


def test_join_force_stops_local_game_that_does_not_exit(tmp_path, monkeypatch):
    process = game(tmp_path)
    monkeypatch.setattr(module.psutil, 'process_iter', Mock(side_effect=[[process], []]))
    monkeypatch.setattr(module.psutil, 'wait_procs', Mock(
        side_effect=[([], [process]), ([process], [])]))
    module.prepare_game_processes_for_room_join(str(tmp_path))
    process.kill.assert_called_once()


def test_join_does_not_kill_another_installation(tmp_path, monkeypatch):
    local, other = game(tmp_path), game(tmp_path / 'other', 43)
    monkeypatch.setattr(module.psutil, 'process_iter', lambda _: [local, other])
    with pytest.raises(RuntimeError, match='请先关闭其他游戏进程'):
        module.prepare_game_processes_for_room_join(str(tmp_path))
    local.terminate.assert_not_called()
    other.terminate.assert_not_called()


def test_join_blocks_when_local_game_cannot_be_stopped(tmp_path, monkeypatch):
    process = game(tmp_path)
    process.terminate.side_effect = module.psutil.AccessDenied(42)
    monkeypatch.setattr(module.psutil, 'process_iter', lambda _: [process])
    with pytest.raises(RuntimeError, match='无法关闭'):
        module.prepare_game_processes_for_room_join(str(tmp_path))


def test_join_failure_blocks_before_room_construction(tmp_path, monkeypatch):
    cleanup = Mock(side_effect=RuntimeError('请先关闭其他游戏进程'))
    monkeypatch.setattr(module, 'prepare_game_processes_for_room_join', cleanup)
    item = Mock()
    item.data.side_effect = lambda role: '10.0.0.2' if role == Qt.UserRole else 'waiting'
    window = SimpleNamespace(
        realpath=str(tmp_path), _room_list_widget=Mock(currentItem=Mock(return_value=item)),
        _find_room_by_ip=lambda _: {'game_version': '1.43'},
        _is_current_room=lambda _: False, _is_in_room=False,
        _local_game_version=lambda: '1.43', _room_page=None, prepare_room_page=Mock())
    warning = Mock()
    method('_on_join_room', Qt=Qt, LOBBY_ROOM_ITEM_ID='lobby',
           _msg_warning=warning, _run_operation_responsively=lambda fn, *args: fn(*args))(window)
    cleanup.assert_called_once_with(str(tmp_path))
    warning.assert_called_once()
    window.prepare_room_page.assert_not_called()
    assert not window._join_process_check_running
