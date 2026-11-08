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


def prepare_game_processes_for_room_join(game_root):
    """Stop this installation's game processes; block on other/unknown games.

    Called only for an explicit room join, before connecting to the host.
    Unlike the general detector, inaccessible processes must block admission.
    """
    root = os.path.normcase(os.path.realpath(game_root))
    names = {name.casefold() for name in GAME_PROCESS_NAMES}

    def scan():
        owned, blocked = [], []
        for process in psutil.process_iter(['name']):
            name = str(process.info.get('name') or '')
            if name.casefold() not in names:
                continue
            label = f'{name}（PID {process.pid}）'
            try:
                if process.status() == psutil.STATUS_ZOMBIE:
                    continue
                executable = process.exe()
                if (executable and os.path.normcase(os.path.realpath(
                        os.path.dirname(executable))) == root):
                    owned.append(process)
                else:
                    blocked.append(label)
            except psutil.NoSuchProcess:
                continue
            except psutil.AccessDenied:
                blocked.append(label + '，无法确认所属目录')
        return owned, blocked

    owned, blocked = scan()
    if blocked:
        raise RuntimeError('请先关闭其他游戏进程后再加入房间：\n' + '\n'.join(blocked))
    for process in owned:
        try:
            logging.info('[MP][JOIN_PROCESS] terminating local game pid=%s exe=%s',
                         process.pid, process.exe())
            process.terminate()
        except psutil.NoSuchProcess:
            pass
        except psutil.AccessDenied as exc:
            raise RuntimeError(
                f'无法关闭本目录的游戏进程（PID {process.pid}），请手动关闭后再加入房间。') from exc
    if owned:
        _, alive = psutil.wait_procs(owned, timeout=2)
        for process in alive:
            try:
                process.kill()
            except psutil.NoSuchProcess:
                pass
            except psutil.AccessDenied as exc:
                raise RuntimeError(
                    f'无法结束游戏进程（PID {process.pid}），请手动关闭后再加入房间。') from exc
        if alive:
            psutil.wait_procs(alive, timeout=2)
    remaining, blocked = scan()
    if remaining or blocked:
        details = blocked + [f'PID {process.pid}' for process in remaining]
        raise RuntimeError('仍有游戏进程运行，请关闭后再加入房间：\n' + '\n'.join(details))
    logging.info('[MP][JOIN_PROCESS] preflight passed; stopped=%d', len(owned))
    return len(owned)
