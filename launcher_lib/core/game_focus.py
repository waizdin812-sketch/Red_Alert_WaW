"""Hand off a foreground launch once. Never follow the user across Alt+Tab."""
import hashlib
import logging
import os
from pathlib import Path
import threading
import time

from launcher_lib.core.display_mode import _read_ddraw

_DDRAW = '6a29d666b6e06d9dfe56d7489a3d88820e514316ff481cf63a9fe7bcbd59ab29'


def _needs_capture(root):
    ini = _read_ddraw(Path(root) / 'ddraw.ini')

    def enabled(key):
        default = ini.getboolean('ddraw', key, fallback=False)
        return ini.getboolean('gamemd', key, fallback=default)

    return (enabled('windowed') and not enabled('fullscreen') and not enabled('devmode')
            and hashlib.sha256((Path(root) / 'ddraw.dll').read_bytes()).hexdigest() == _DDRAW)


def _game_window(gui, owner, games):
    found = []

    def check(hwnd, _):
        if (owner(hwnd) in games and gui.IsWindowVisible(hwnd)
                and not gui.IsIconic(hwnd)
                and gui.GetClassName(hwnd).strip().lower() == "yuri's revenge"):
            _, _, width, height = gui.GetClientRect(hwnd)
            if width >= 320 and height >= 200:
                found.append((hwnd, width, height))

    gui.EnumWindows(check, None)
    return found[0] if found else None


def _capture(gui, window):
    hwnd, width, height = window
    # cnc-ddraw-ra2 handles this parent notification by locking an unlocked
    # cursor. It is not a click on the map or a global input event.
    x, y = gui.ScreenToClient(hwnd, gui.GetCursorPos())
    if not (0 <= x < width and 0 <= y < height):
        x, y = width // 2, height // 2
    if gui.GetForegroundWindow() == hwnd and not gui.IsIconic(hwnd):
        gui.SendMessageTimeout(hwnd, 0x210, 0x207, (y << 16) | x, 0x2, 300)
        logging.info('[GameFocus] notified windowed renderer hwnd=%s', hwnd)


def _handoff(gui, owner, games, capture, seconds, stop):
    deadline = time.monotonic() + seconds
    seen = None
    attempted = False
    active = False
    while time.monotonic() < deadline and not stop.wait(.15):
        fg = gui.GetForegroundWindow()
        if not fg:
            continue
        pid = owner(fg)
        ids = games()
        if pid != os.getpid() and pid not in ids:
            logging.info('[GameFocus] foreground changed to pid=%s, leaving focus alone', pid)
            return
        if not ids:
            if seen:
                return
            continue
        window = _game_window(gui, owner, ids)
        if not window:
            if active:
                return
            continue
        hwnd = window[0]
        if fg != hwnd:
            if active or pid in ids:
                return
            if not attempted and gui.GetForegroundWindow() == fg:
                attempted = True
                gui.SetForegroundWindow(hwnd)
            continue
        active = True
        if seen != window:
            seen = window
            since = time.monotonic()
            logging.info('[GameFocus] foreground game pid=%s window=%s', pid, window)
        elif time.monotonic() - since >= .6:
            if capture:
                _capture(gui, window)
            return


def trace_game_focus(root, seconds=15, stop=None):
    if os.name != 'nt':
        return

    def run():
        try:
            import win32gui
            import win32process
            from launcher_lib.utils.game_process import iter_game_processes

            def owner(hwnd):
                return win32process.GetWindowThreadProcessId(hwnd)[1]

            def games():
                return {p.pid for p in iter_game_processes(('gamemd.exe',), root)}

            _handoff(win32gui, owner, games, _needs_capture(root), seconds,
                     stop or threading.Event())
        except Exception:
            logging.exception('[GameFocus] window handoff failed')
    threading.Thread(target=run, name='GameFocusTrace', daemon=True).start()
