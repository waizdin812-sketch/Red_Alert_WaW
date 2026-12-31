"""Shared launch reservation for single-player and network rooms."""
from contextlib import contextmanager
from functools import wraps
import hashlib
import logging
import os
import subprocess
import threading
import time

from launcher_lib.utils.game_process import is_game_process_running
from launcher_lib.core.dev_rules import prepare_rules, restore_rules

_lock = threading.Lock()
_active = {}


@contextmanager
def _launch_guard(root):
    """Reserve this installation across Windows launchers until the game exits."""
    if os.name != 'nt':
        yield
        return
    import ctypes
    from ctypes import wintypes

    kernel = ctypes.WinDLL('kernel32', use_last_error=True)
    create = kernel.CreateEventW
    create.argtypes = (wintypes.LPVOID, wintypes.BOOL, wintypes.BOOL, wintypes.LPCWSTR)
    create.restype = wintypes.HANDLE
    kernel.CloseHandle.argtypes = (wintypes.HANDLE,)
    name = 'WAWGameLaunch-' + hashlib.sha256(root.encode('utf-8')).hexdigest()
    handle = create(None, True, False, name)
    error = ctypes.get_last_error()
    if not handle:
        raise ctypes.WinError(error)
    try:
        if error == 183:  # ERROR_ALREADY_EXISTS
            raise RuntimeError('当前目录的游戏正在启动或运行。')
        yield
    finally:
        kernel.CloseHandle(handle)


def launch_syringe(root, command, *, env=None, before_spawn=None, launch_failed=None,
                   diagnostics=None, singleplayer=False):
    root = os.path.normcase(os.path.abspath(root))
    def stage(message):
        if diagnostics is not None:
            diagnostics.set_stage(message)
    stage('等待启动互斥锁并检查已有游戏进程')
    with _lock:
        previous = _active.get(root)
        if previous is not None or is_game_process_running(game_root=root):
            raise RuntimeError('游戏正在启动或运行，请先退出当前游戏，再开始新的一局。')
        guard = _launch_guard(root)
        guard.__enter__()
        override = False
        def release():
            try:
                if override:
                    restore_rules(root)
            except Exception:
                logging.exception('[GameLaunch] failed to restore original MIX root=%s', root)
            finally:
                guard.__exit__(None, None, None)
        try:
            stage('再次检查游戏进程')
            if is_game_process_running(game_root=root):
                raise RuntimeError('当前目录的游戏已经运行。')
            override = prepare_rules(root, singleplayer)
            if before_spawn is not None:
                stage('执行启动前准备回调')
                before_spawn()
            from launcher_lib.core.display_mode import prepare_game_display
            stage('准备 ddraw.ini 显示配置')
            prepare_game_display(root)
            kwargs = dict(cwd=root, shell=True, close_fds=False)
            if env is not None:
                kwargs['env'] = env
            stage('调用 Popen 启动 Syringe')
            process = subprocess.Popen(command, **kwargs)
            if diagnostics is not None:
                diagnostics.process_submitted(process)
        except BaseException:
            if launch_failed is not None:
                try:
                    launch_failed()
                except Exception:
                    logging.exception('[GameLaunch] failed launch cleanup root=%s', root)
            release()
            raise
        _active[root] = process
    focus_stop = threading.Event()
    def wait_for_exit():
        try:
            code = process.wait()
            logging.info('[GameLaunch] injector exited pid=%s code=%s root=%s',
                         process.pid, code, root)
            while is_game_process_running(game_root=root):
                time.sleep(0.5)
            logging.info('[GameLaunch] game process exited root=%s', root)
        finally:
            focus_stop.set()
            release()
            with _lock:
                _active.pop(root, None)
    threading.Thread(target=wait_for_exit, name='GameLaunchWait', daemon=True).start()
    from launcher_lib.core.game_focus import trace_game_focus
    trace_game_focus(root, stop=focus_stop)
    return process


def game_launch_active(root):
    root = os.path.normcase(os.path.abspath(root))
    with _lock:
        if root in _active:
            return True
    return is_game_process_running(game_root=root)


def protect_start(button_name):
    """Reserve the UI before modal dialogs can dispatch another click."""
    def decorate(method):
        @wraps(method)
        def wrapped(self, *args, **kwargs):
            if getattr(self, '_start_request_busy', False):
                return
            root = getattr(self, 'realpath', None) or os.getcwd()
            trace = None
            if button_name == 'start_btn' and method.__name__ == '_on_start_game':
                from launcher_lib.core.game_start_diagnostics import GameStartDiagnostics
                trace = GameStartDiagnostics(root)
                self._game_start_diagnostics = trace
            sync_menu = getattr(self, '_sync_game_menu', None)
            try:
                busy = sync_menu() if sync_menu is not None else game_launch_active(root)
            except Exception:
                if trace is not None:
                    trace.finish('检查已有游戏进程失败')
                raise
            if busy:
                if trace is not None:
                    trace.finish('忽略重复启动，已有游戏正在启动或运行')
                logging.info('[GameLaunch] ignored duplicate start root=%s', root)
                return
            self._start_request_busy = True
            button = getattr(self, button_name, None)
            enabled = button.isEnabled() if button is not None else False
            text = button.text() if button is not None else ''
            try:
                if button is not None:
                    button.setEnabled(False)
                    button.setText('正在启动…')
                if sync_menu is not None:
                    sync_menu()
                return method(self, *args, **kwargs)
            except Exception as exc:
                if trace is not None:
                    trace.finish(f'启动请求失败：{exc}')
                logging.exception('[GameLaunch] start request failed root=%s', root)
                from PyQt5.QtWidgets import QMessageBox
                QMessageBox.warning(self, '启动游戏失败', str(exc))
            finally:
                self._start_request_busy = False
                if trace is not None and not trace.submitted:
                    trace.finish('启动准备已结束，未提交游戏启动命令（取消或失败）')
                if button is not None:
                    button.setText(text)
                    if button_name == 'start_btn':
                        button.setEnabled(enabled)
                    elif hasattr(self, '_update_start_button_state'):
                        self._update_start_button_state()
                if sync_menu is not None:
                    sync_menu()
        return wrapped
    return decorate
