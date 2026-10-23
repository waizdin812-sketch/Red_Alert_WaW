"""Exercise production methods with UI/network boundaries stubbed out."""
import ast
import hashlib
import logging
import os
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

from launcher_lib.core.mp_spawn_config import apply_map_directives, log_spawn_endpoints

SOURCE = Path(__file__).resolve().parents[1] / 'launcher_lib/ui/multiplayer_window.py'


def method(name, **globals_):
    tree = ast.parse(SOURCE.read_text(encoding='utf-8'))
    cls = next(n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == 'MultiPlayerWindow')
    node = next(n for n in cls.body if isinstance(n, ast.FunctionDef) and n.name == name)
    namespace = dict(os=os, logging=logging, hashlib=hashlib,
                     apply_map_directives=apply_map_directives, log_spawn_endpoints=log_spawn_endpoints)
    from launcher_lib.core.mp_spawn_config import (validate_multiplayer_port,
        validate_peer_routes, MULTIPLAYER_GAME_PORT)
    namespace['validate_multiplayer_port'] = validate_multiplayer_port
    namespace['MULTIPLAYER_GAME_PORT'] = MULTIPLAYER_GAME_PORT
    namespace['validate_peer_routes'] = validate_peer_routes
    namespace.update(globals_)
    exec(compile(ast.Module(body=[node], type_ignores=[]), str(SOURCE), 'exec'), namespace)
    return namespace[name]


def test_map_and_client_prepare_share_installation_root(tmp_path, monkeypatch):
    root = tmp_path / 'game'
    root.mkdir()
    elsewhere = tmp_path / 'elsewhere'
    elsewhere.mkdir()
    monkeypatch.chdir(elsewhere)
    raw = b'[Map]\nSize=0,0,64,64\n'
    mix = SimpleNamespace(hash_map={'test.map': 'entry'},
                          filename_to_key=lambda name: name, read=lambda entry: raw)
    window = SimpleNamespace(realpath=str(root), _my_n2n_ip='10.0.0.1',
                             _get_mix_maps=lambda: mix, mix99=None)
    write_map = method('_write_multiplayer_spawn_map')
    window._write_multiplayer_spawn_map = lambda *args: write_map(window, *args)
    window._add_chat_system_msg = Mock()
    window._set_game_ui_locked = Mock()
    window._refresh_player_grid = Mock()
    window._ensure_gamemd_jump_patched = lambda: True
    window._room_client = Mock()
    window._btn_ready = Mock()
    critical = Mock()
    prepare = method('_on_game_starting', _msg_critical=critical)
    content = '[Settings]\nGameID=123\nPort=1234\n'
    prepare(window, 'match1', content, {'map_section': 'test',
             'spawnmap_sha256': hashlib.sha256(raw).hexdigest()})
    assert (root / 'spawn.ini').read_text() == content
    assert (root / 'spawnmap.ini').read_bytes() == raw
    assert not list(elsewhere.iterdir())
    window._room_client.send_game_ready.assert_called_once_with('match1')
    critical.assert_not_called()


def test_host_and_client_launch_use_same_root(tmp_path, monkeypatch):
    root = tmp_path / 'game'
    root.mkdir()
    elsewhere = tmp_path / 'elsewhere'
    elsewhere.mkdir()
    monkeypatch.chdir(elsewhere)
    for host in (True, False):
        timer = Mock()
        critical = Mock()
        window = SimpleNamespace(realpath=str(root), _pending_game_id='match1',
            _prepared_client_game_id='match1', _room_settings={},
            _collect_room_settings=lambda: {}, game_start_requested=Mock(),
            _room_server=Mock(), _set_game_ui_locked=Mock(),
            _restore_waiting_after_start_failure=Mock(), _start_game_process_monitor=Mock(),
            _launch_syringe_with_diagnostics=Mock(), _log_multiplayer_key_report=Mock())
        record = method('_log_multiplayer_runtime_files')
        window._log_multiplayer_runtime_files = lambda game_id: record(window, game_id)
        launch = method('_launch_host_game' if host else '_on_game_launching',
                        QTimer=timer, _msg_critical=critical)
        launch(window, 'match1')
        window._launch_syringe_with_diagnostics.assert_called_once_with('match1')
        timer.singleShot.assert_called_once_with(2000, window._start_game_process_monitor)
        critical.assert_not_called()
