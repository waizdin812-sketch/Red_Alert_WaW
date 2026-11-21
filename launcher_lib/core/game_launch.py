"""Shared launch reservation for single-player and network rooms."""
from functools import wraps
import logging
import os
import subprocess
import threading
import time

from launcher_lib.utils.game_process import is_game_process_running
from launcher_lib.core.patch.patch_io import patch_lock

_lock = threading.Lock()
_active = {}
DEFERRED_START = object()


def launch_syringe(root, command, *, env=None, before_spawn=None, launch_failed=None):
    root = os.path.normcase(os.path.abspath(root))
    with _lock:
        previous = _active.get(root)
        if previous is not None or is_game_process_running(game_root=root):
            raise RuntimeError('游戏正在启动或运行，请先退出当前游戏，再开始新的一局。')
        # Use the same cross-process lock as the patch manager. Keep it until
        # Syringe exits, so a second launcher cannot patch a running game.
        guard = patch_lock(os.path.join(root, 'gamemd.exe'))
        guard.__enter__()
        try:
            if is_game_process_running(game_root=root):
                raise RuntimeError('当前目录的游戏已经运行。')
            if before_spawn is not None:
                before_spawn()
            from launcher_lib.core.display_mode import prepare_windowed_placement
            prepare_windowed_placement(root)
            kwargs = dict(cwd=root, shell=True, close_fds=False)
            if env is not None:
                kwargs['env'] = env
            process = subprocess.Popen(command, **kwargs)
        except BaseException:
            if launch_failed is not None:
                try:
                    launch_failed()
                except Exception:
                    logging.exception('[GameLaunch] failed launch cleanup root=%s', root)
            guard.__exit__(None, None, None)
            raise
        _active[root] = process
    def wait_for_exit():
        try:
            code = process.wait()
            logging.info('[GameLaunch] injector exited pid=%s code=%s root=%s',
                         process.pid, code, root)
            while is_game_process_running(game_root=root):
                time.sleep(0.5)
            logging.info('[GameLaunch] game process exited root=%s', root)
        finally:
            guard.__exit__(None, None, None)
            with _lock:
                _active.pop(root, None)
    threading.Thread(target=wait_for_exit, name='GameLaunchWait', daemon=True).start()
    from launcher_lib.core.game_focus import trace_game_focus
    trace_game_focus(root)
    return process


def protect_start(button_name):
    """Reserve the UI before modal dialogs can dispatch another click."""
    def decorate(method):
        @wraps(method)
        def wrapped(self, *args, **kwargs):
            if getattr(self, '_start_request_busy', False):
                return
            root = getattr(self, 'realpath', None) or os.getcwd()
            root = os.path.normcase(os.path.abspath(root))
            with _lock:
                busy = root in _active
            if busy or is_game_process_running(game_root=root):
                logging.info('[GameLaunch] ignored duplicate start root=%s', root)
                return
            self._start_request_busy = True
            button = getattr(self, button_name, None)
            enabled = button.isEnabled() if button is not None else False
            text = button.text() if button is not None else ''
            if button is not None:
                button.setEnabled(False)
                button.setText('正在启动…')
            try:
                result = method(self, *args, **kwargs)
                if result is DEFERRED_START:
                    self._deferred_start_button = (button_name, button, enabled, text)
                return result
            except Exception as exc:
                logging.exception('[GameLaunch] start request failed root=%s', root)
                from PyQt5.QtWidgets import QMessageBox
                QMessageBox.warning(self, '启动游戏失败', str(exc))
            finally:
                if not getattr(self, '_deferred_start_button', None):
                    self._start_request_busy = False
                if button is not None and not getattr(self, '_deferred_start_button', None):
                    button.setText(text)
                    if button_name == 'start_btn':
                        # Keep single-player visibly disabled through process
                        # creation and gameplay; restore after failure or exit.
                        from PyQt5.QtCore import QTimer
                        def restore():
                            with _lock:
                                active = root in _active
                            if active or is_game_process_running(game_root=root):
                                button.setText('游戏启动中 / 运行中')
                                QTimer.singleShot(500, restore)
                            else:
                                button.setText(text)
                                button.setEnabled(enabled)
                        restore()
                    else:
                        self._update_start_button_state()
        return wrapped
    return decorate


def finish_deferred_start(owner, button_name):
    """Release a start request after its background preparation completes."""
    state = getattr(owner, '_deferred_start_button', None)
    owner._deferred_start_button = None
    owner._start_request_busy = False
    if not state or state[0] != button_name:
        return
    _, button, enabled, text = state
    if button is None:
        return
    if button_name == 'start_btn':
        from PyQt5.QtCore import QTimer

        root = os.path.normcase(os.path.abspath(
            getattr(owner, 'realpath', None) or os.getcwd()))

        def restore():
            with _lock:
                active = root in _active
            if active or is_game_process_running(game_root=root):
                button.setText('游戏启动中 / 运行中')
                QTimer.singleShot(500, restore)
            else:
                button.setText(text)
                button.setEnabled(enabled)

        restore()
    elif hasattr(owner, '_update_start_button_state'):
        owner._update_start_button_state()
