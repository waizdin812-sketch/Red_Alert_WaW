"""Exercise production methods with UI/network boundaries stubbed out."""
import ast
import hashlib
import logging
import os
import subprocess
import threading
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

from launcher_lib.core.mp_spawn_config import apply_map_directives, log_spawn_endpoints

SOURCE = Path(__file__).resolve().parents[1] / 'ui/multiplayer_window.py'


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


def test_room_launch_passes_the_re_capture_opt_in_to_syringe(tmp_path, monkeypatch):
    launches = []

    def launch(root, command, *, env):
        launches.append((root, command, env.copy()))
        return SimpleNamespace(pid=123)

    class BackgroundThread:
        def __init__(self, *args, **kwargs):
            pass

        def start(self):
            pass

    monkeypatch.setattr(subprocess, 'run', lambda *args, **kwargs:
                        SimpleNamespace(returncode=0, stdout='', stderr=''))
    launch_game = method(
        '_launch_syringe_with_diagnostics',
        launch_syringe=launch,
        append_snapshot=lambda *args: None,
        key_input_evidence=lambda root: {},
        threading=SimpleNamespace(Thread=BackgroundThread),
    )
    for checked, expected in ((False, '0'), (True, '1')):
        window = SimpleNamespace(
            realpath=str(tmp_path), _is_host=True, _room_server=None,
            _room_client=None, _room_record_re_for_game=checked)
        launch_game(window, 'match')
        assert launches[-1][2]['WAW_ENABLE_FUCK_RE'] == expected


def test_client_uses_the_host_re_capture_setting():
    prepare_game = method(
        '_on_game_starting',
        log_spawn_endpoints=lambda content: [],
        validate_peer_routes=lambda endpoints, ip: [{'ok': False}],
        _msg_critical=Mock(),
    )
    for enabled in (False, True):
        window = SimpleNamespace(
            _my_n2n_ip='10.0.0.2', _room_client=Mock(),
            _add_chat_system_msg=Mock(), _btn_ready=Mock(),
            _refresh_player_grid=Mock(),
        )
        prepare_game(window, 'match', '', {'record_re': enabled})
        assert window._room_record_re_for_game is enabled


def test_host_only_waits_for_remote_players(tmp_path):
    (tmp_path / 'spawnmap.ini').write_bytes(b'[Map]')
    timer = Mock()
    start = method('_on_start_game', protect_start=lambda name: lambda f: f,
                   QTimer=timer, log_spawn_endpoints=lambda content: [],
                   validate_peer_routes=lambda *args: [])
    ready = method('_on_client_game_ready')
    for players in ({'host'}, {'host', 'guest'}):
        window = Mock(realpath=str(tmp_path), _room_game_status='waiting',
                      _is_host=True, _my_player_id='host', _option_checks={},
                      battle_modes={}, _filtered_room_maps=[{'section': 'test'}],
                      _room_players={pid: {'ready': True} for pid in players},
                      _room_ping_results={'guest': 10})
        window._room_map_random_cb.isChecked.return_value = False
        window._room_map_list.currentRow.return_value = 0
        window._generate_multiplayer_spawn_ini.return_value = dict.fromkeys(players, '[Settings]')
        start(window)
        game_id = window._pending_game_id
        assert window._pending_game_players == players - {'host'}
        if 'guest' in players:
            window._launch_host_game.assert_not_called()
            ready(window, 'guest', game_id)
            ready(window, 'guest', game_id)
        window._launch_host_game.assert_called_once_with(game_id)
