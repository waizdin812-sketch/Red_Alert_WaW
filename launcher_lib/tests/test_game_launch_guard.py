import contextlib
import threading
from types import SimpleNamespace
from unittest.mock import Mock
import pytest
from launcher_lib.core import game_launch as launch


def test_duplicate_launch_blocked_until_injector_exits(monkeypatch, tmp_path):
    started = threading.Event()
    exit_process = threading.Event()
    released = threading.Event()
    @contextlib.contextmanager
    def guard(path):
        started.set()
        try:
            yield
        finally:
            released.set()
    process = Mock(pid=123)
    process.wait.side_effect = lambda: exit_process.wait(3)
    popen = Mock(return_value=process)
    monkeypatch.setattr(launch, 'patch_lock', guard)
    monkeypatch.setattr(launch.subprocess, 'Popen', popen)
    monkeypatch.setattr(launch, 'is_game_process_running', lambda **kw: False)
    try:
        assert launch.launch_syringe(str(tmp_path), 'command') is process
        with pytest.raises(RuntimeError):
            launch.launch_syringe(str(tmp_path), 'command')
        assert popen.call_count == 1
        assert started.is_set() and not released.is_set()
    finally:
        exit_process.set()
    assert released.wait(3)


def test_guard_remains_held_after_injector_detaches_until_game_exits(monkeypatch, tmp_path):
    injector_exit = threading.Event()
    game_exit = threading.Event()
    game_running = threading.Event()
    released = threading.Event()

    @contextlib.contextmanager
    def guard(path):
        try:
            yield
        finally:
            released.set()

    process = Mock(pid=456)
    process.wait.side_effect = lambda: injector_exit.wait(3)

    def start_process(*args, **kwargs):
        game_running.set()
        return process

    monkeypatch.setattr(launch, 'patch_lock', guard)
    monkeypatch.setattr(launch.subprocess, 'Popen', start_process)
    monkeypatch.setattr(launch, 'is_game_process_running',
                        lambda **kw: game_running.is_set())
    monkeypatch.setattr(launch.time, 'sleep', lambda seconds: game_exit.wait(3))

    launch.launch_syringe(str(tmp_path), 'command')
    injector_exit.set()
    assert not released.wait(0.1)
    with pytest.raises(RuntimeError):
        launch.launch_syringe(str(tmp_path), 'command')

    game_running.clear()
    game_exit.set()
    assert released.wait(3)


def test_process_creation_error_releases_guard(monkeypatch, tmp_path):
    released = []
    @contextlib.contextmanager
    def guard(path):
        try:
            yield
        finally:
            released.append(True)
    monkeypatch.setattr(launch, 'patch_lock', guard)
    monkeypatch.setattr(launch, 'is_game_process_running', lambda **kw: False)
    monkeypatch.setattr(launch.subprocess, 'Popen', Mock(side_effect=OSError('busy')))
    with pytest.raises(OSError):
        launch.launch_syringe(str(tmp_path), 'command')
    assert released == [True]
    assert str(tmp_path).lower() not in launch._active


def test_running_game_is_never_launched_again(monkeypatch, tmp_path):
    monkeypatch.setattr(launch, 'is_game_process_running', lambda **kw: True)
    popen = Mock()
    monkeypatch.setattr(launch.subprocess, 'Popen', popen)
    with pytest.raises(RuntimeError):
        launch.launch_syringe(str(tmp_path), 'command')
    popen.assert_not_called()


def test_launch_forwards_explicit_capture_environment(monkeypatch,tmp_path):
    @contextlib.contextmanager
    def guard(path):
        yield
    process=Mock(pid=77)
    process.wait.return_value=0
    popen=Mock(return_value=process)
    monkeypatch.setattr(launch,'patch_lock',guard)
    monkeypatch.setattr(launch,'is_game_process_running',lambda **kw:False)
    monkeypatch.setattr(launch.subprocess,'Popen',popen)
    launch.launch_syringe(str(tmp_path),'command',env={'WAW_RE_GATE_TOKEN':'token'})
    assert popen.call_args.kwargs['env']=={'WAW_RE_GATE_TOKEN':'token'}


def test_capture_gate_setup_and_failed_cleanup_run_inside_launch_guard(monkeypatch,tmp_path):
    active=[]
    @contextlib.contextmanager
    def guard(path):
        active.append('locked')
        try: yield
        finally: active.clear()
    monkeypatch.setattr(launch,'patch_lock',guard)
    monkeypatch.setattr(launch,'is_game_process_running',lambda **kw:False)
    def fail(*args,**kwargs):
        assert active==['locked','prepared']
        raise OSError('syringe failed')
    monkeypatch.setattr(launch.subprocess,'Popen',fail)
    def prepare():
        assert active==['locked']
        active.append('prepared')
    def cleanup():
        assert active==['locked','prepared']
        active.append('cleaned')
    with pytest.raises(OSError,match='syringe failed'):
        launch.launch_syringe(str(tmp_path),'command',before_spawn=prepare,launch_failed=cleanup)
    assert active==[]


def test_reentrant_click_is_ignored_and_button_restored(monkeypatch, tmp_path):
    monkeypatch.setattr(launch, 'is_game_process_running', lambda **kw: False)
    calls = []
    button = Mock()
    button.isEnabled.return_value = True
    button.text.return_value = '开始游戏'
    @launch.protect_start('start_btn')
    def start(owner):
        calls.append(True)
        assert owner._start_request_busy
        start(owner)
    owner = SimpleNamespace(realpath=str(tmp_path), start_btn=button)
    start(owner)
    assert calls == [True]
    assert not owner._start_request_busy
    assert button.setEnabled.call_args.args == (True,)


def test_deferred_start_keeps_button_reserved_until_background_completion(monkeypatch, tmp_path):
    monkeypatch.setattr(launch, 'is_game_process_running', lambda **kw: False)
    button = Mock()
    button.isEnabled.return_value = True
    button.text.return_value = 'Start'
    owner = SimpleNamespace(
        realpath=str(tmp_path),
        _btn_start_game=button,
        _update_start_button_state=Mock(),
    )

    @launch.protect_start('_btn_start_game')
    def start(_owner):
        return launch.DEFERRED_START

    assert start(owner) is launch.DEFERRED_START
    assert owner._start_request_busy
    button.setEnabled.assert_called_once_with(False)
    owner._update_start_button_state.assert_not_called()

    launch.finish_deferred_start(owner, '_btn_start_game')

    assert not owner._start_request_busy
    owner._update_start_button_state.assert_called_once_with()


@pytest.mark.parametrize('page', ['multiplayer_window.py', 'singleplayer_window.py'])
def test_production_start_handler_accepts_clicked_boolean(page, monkeypatch, tmp_path):
    import ast
    import inspect
    from pathlib import Path
    source = Path(__file__).resolve().parents[1] / 'launcher_lib/ui' / page
    tree = ast.parse(source.read_text(encoding='utf-8-sig'))
    node = next(n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef) and n.name == '_on_start_game')
    # Exercise the production signature through its real guard without starting a game.
    node.body = [ast.Pass()]
    node.decorator_list = []
    ast.fix_missing_locations(node)
    namespace = {}
    exec(compile(ast.Module(body=[node], type_ignores=[]), str(source), 'exec'), namespace)
    handler = namespace['_on_start_game']
    button_name = '_btn_start_game' if page.startswith('multi') else 'start_btn'
    monkeypatch.setattr(launch, 'is_game_process_running', lambda **kw: False)
    button = Mock()
    button.isEnabled.return_value = True
    owner = SimpleNamespace(realpath=str(tmp_path), _update_start_button_state=Mock())
    setattr(owner, button_name, button)
    wrapped = launch.protect_start(button_name)(handler)
    with __import__('unittest.mock', fromlist=['patch']).patch('PyQt5.QtWidgets.QMessageBox.warning') as warning:
        wrapped(owner, False)
        wrapped(owner, True)
        wrapped(owner)
        warning.assert_not_called()
    assert not owner._start_request_busy


def test_singleplayer_launch_disables_re_capture(monkeypatch, tmp_path):
    from launcher_lib.ui import singleplayer_window

    calls = []
    process = object()
    monkeypatch.setattr(singleplayer_window, 'launch_syringe',
                        lambda root, command, *, env: calls.append((root, command, env)) or process)
    owner = SimpleNamespace(game_start_requested=Mock(), realpath=str(tmp_path))
    config = {'map_name': 'test.map'}

    singleplayer_window.SinglePlayerWindow._launch_singleplayer_game(owner, config)

    owner.game_start_requested.emit.assert_called_once_with(config)
    assert calls[0][2]['WAW_ENABLE_FUCK_RE'] == '0'
    assert owner._syringe_process is process
