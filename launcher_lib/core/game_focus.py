"""Bounded passive foreground diagnostics; never activate another window."""
import logging
import os
import threading
import time


def trace_game_focus(root, seconds=30):
    if os.name != 'nt':
        return
    def run():
        try:
            import ctypes
            from ctypes import wintypes
            import psutil
            import configparser
            settings = configparser.ConfigParser(interpolation=None, strict=False)
            settings.read(os.path.join(root, 'ddraw.ini'), encoding='utf-8-sig')
            keys = ('fullscreen', 'windowed', 'renderer', 'nonexclusive',
                    'noactivateapp', 'width', 'height', 'savesettings')
            logging.info('[GameFocus] ddraw=%s',
                         {key: settings.get('ddraw', key, fallback='unset') for key in keys})
            from launcher_lib.utils.game_process import iter_game_processes
            user32 = ctypes.windll.user32
            user32.GetForegroundWindow.restype = wintypes.HWND
            user32.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
            user32.IsIconic.argtypes = [wintypes.HWND]
            last = None
            deadline = time.monotonic() + seconds
            while time.monotonic() < deadline:
                hwnd = user32.GetForegroundWindow()
                pid = wintypes.DWORD()
                user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
                try:
                    name = psutil.Process(pid.value).name()
                except (psutil.Error, ValueError):
                    name = 'unknown'
                games = tuple(p.pid for p in iter_game_processes(('gamemd.exe',), root))
                state = (pid.value, name, games)
                if state != last:
                    logging.info('[GameFocus] foreground_pid=%s foreground_exe=%s game_pids=%s game_foreground=%s',
                                 pid.value, name, games, pid.value in games)
                    last = state
                time.sleep(.25)
        except Exception:
            logging.exception('[GameFocus] diagnostic failed')
    threading.Thread(target=run, name='GameFocusTrace', daemon=True).start()
