"""Single process-level game detector, shared by Python and native callbacks.

This reports live processes, not whether a match has reached its first frame.
Memory-reader PID/handle validation is deliberately a different responsibility.
"""
import logging
import os

import psutil

GAME_PROCESS_NAMES = ('gamemd.exe', 'YURI.exe', 'ra2md.exe', 'ra2.exe', 'game.exe')


def iter_game_processes(process_names=GAME_PROCESS_NAMES, game_root=None):
    names = {str(name).lower() for name in process_names}
    root = os.path.normcase(os.path.abspath(game_root)) if game_root else None
    try:
        # Windows status() can enumerate threads and hold the GIL. Filter names
        # first, never query status/exe/cwd for every desktop process.
        for process in psutil.process_iter(['name']):
            if str(process.info.get('name') or '').lower() not in names:
                continue
            try:
                if process.status() in (psutil.STATUS_ZOMBIE, psutil.STATUS_STOPPED):
                    continue
                if root:
                    directory = process.cwd()
                    if not directory:
                        executable = process.exe()
                        directory = os.path.dirname(executable) if executable else None
                    if not directory or os.path.normcase(os.path.abspath(directory)) != root:
                        continue
                yield process
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                continue
    except Exception:
        logging.exception('Game process detection failed')


def is_game_process_running(process_names=GAME_PROCESS_NAMES, game_root=None):
    return next(iter_game_processes(process_names, game_root), None) is not None
