"""Coordinate launcher-owned preview renderers with short MIX file swaps."""
from contextlib import contextmanager
import os
import subprocess
import threading
import time


_lock = threading.Lock()
_renderers = {}


def _key(root):
    return os.path.normcase(os.path.realpath(root))


@contextmanager
def switching_mix(root):
    # CNCMaps keeps MIX handles open until exit. Only interrupt our own
    # disposable preview jobs for this installation, never the game.
    key = _key(root)
    with _lock:
        for proc, interrupted in _renderers.get(key, {}).items():
            if proc.poll() is None:
                interrupted.set()
                proc.terminate()
                proc.wait(timeout=3)
        yield


def replace_mix(source, target):
    with switching_mix(target.parent):
        for delay in (0.05, 0.1, 0.2, 0.4, 0.8, None):
            try:
                os.replace(source, target)
                return
            except PermissionError as exc:
                if getattr(exc, 'winerror', None) not in (5, 32, 33) or delay is None:
                    raise
                time.sleep(delay)


def run_renderer(cmd, timeout=60):
    """Retry interrupted renders after the rules file is in place."""
    key = _key(cmd[cmd.index('-m') + 1])
    while True:
        interrupted = threading.Event()
        with _lock:
            proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                    creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
            _renderers.setdefault(key, {})[proc] = interrupted
        try:
            with proc:
                try:
                    out, err = proc.communicate(timeout=timeout)
                except subprocess.TimeoutExpired:
                    proc.kill()
                    proc.communicate()
                    raise
        finally:
            with _lock:
                del _renderers[key][proc]
                if not _renderers[key]:
                    del _renderers[key]
        if not interrupted.is_set():
            return subprocess.CompletedProcess(cmd, proc.returncode, out, err)
