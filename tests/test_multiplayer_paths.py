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
    tree = ast.parse(SOURCE.read_text(encoding='utf-8-sig'))
    cls = next(n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == 'MultiPlayerWindow')
    node = next(n for n in cls.body if isinstance(n, ast.FunctionDef) and n.name == name)
    import time
    namespace = dict(os=os, logging=logging, hashlib=hashlib, time=time,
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
                             _my_player_id='client-1', map_list=[],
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


def test_host_launch_starts_synchronized_countdown(tmp_path, monkeypatch):
    root = tmp_path / 'game'
    root.mkdir()
    elsewhere = tmp_path / 'elsewhere'
    elsewhere.mkdir()
    monkeypatch.chdir(elsewhere)
    window = SimpleNamespace(_pending_game_id='match1', _room_server=Mock(),
                             _begin_launch_countdown=Mock())
    launch = method('_launch_host_game')
    launch(window, 'match1')
    window._room_server.broadcast_to_all.assert_called_once()
    message = window._room_server.broadcast_to_all.call_args.args[0]
    assert message['type'] == 'game_countdown'
    assert message['game_id'] == 'match1'
    window._begin_launch_countdown.assert_called_once()
    assert window._begin_launch_countdown.call_args.args[0] == 'match1'
    assert window._begin_launch_countdown.call_args.kwargs == {'host': True}
