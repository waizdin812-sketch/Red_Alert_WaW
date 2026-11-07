"""One diagnostic log per launcher session, retaining the newest five."""
from datetime import datetime
import logging
import os
from pathlib import Path
import re
import threading
import time

_SESSION_NAME = re.compile(r'^报错文档_\d{8}_\d{6}_\d{6}_\d+(?:_\d+)?\.txt$')


class RoutineDiagnosticFilter(logging.Filter):
    """Rate-limit only known polling telemetry; never suppress errors."""

    def __init__(self, interval=60, clock=time.monotonic):
        super().__init__()
        self.interval = interval
        self.clock = clock
        self._states = {}
        self._lock = threading.Lock()

    def filter(self, record):
        if record.levelno >= logging.ERROR or record.exc_info:
            return True
        message = record.getMessage()
        if message.startswith('[CPU benchmark] native_v'):
            key = 'cpu-score'
        elif message.startswith('[CPU benchmark] sample spread exceeds'):
            key = 'cpu-spread'
        else:
            match = re.match(r'\[performance\] stage=(\S+) elapsed=', message)
            if not match:
                return True
            key = ('performance', match.group(1))
        now = self.clock()
        with self._lock:
            last, skipped = self._states.get(key, (None, 0))
            if last is not None and now - last < self.interval:
                self._states[key] = (last, skipped + 1)
                return False
            self._states[key] = (now, 0)
        if skipped:
            record.msg = message + f' [此前省略同类周期记录 {skipped} 条]'
            record.args = ()
        return True


def create_session_log(directory='.', keep=5):
    if keep < 1:
        raise ValueError('keep must be positive')
    directory = Path(directory).resolve()
    directory.mkdir(parents=True, exist_ok=True)
    stem = '报错文档_' + datetime.now().strftime('%Y%m%d_%H%M%S_%f') + '_' + str(os.getpid())
    suffix = 0
    while True:
        path = directory / (stem + (f'_{suffix}' if suffix else '') + '.txt')
        try:
            stream = path.open('x', encoding='utf-8')
            break
        except FileExistsError:
            suffix += 1
    # Keep the current file open while pruning: an active Windows session's
    # log cannot be deleted, so never truncate or reuse its filename.
    with stream:
        candidates = []
        for candidate in directory.iterdir():
            if _SESSION_NAME.fullmatch(candidate.name) and candidate.is_file():
                try:
                    candidates.append((candidate.stat().st_mtime_ns, candidate.name, candidate))
                except FileNotFoundError:
                    continue
        candidates.sort()
        remaining = len(candidates)
        for _, _, candidate in candidates:
            if remaining <= keep:
                break
            if candidate == path:
                continue
            try:
                candidate.unlink()
                remaining -= 1
            except FileNotFoundError:
                remaining -= 1
            except OSError as exc:
                # A concurrent launcher or permissions may prevent deletion.
                # Preserve its evidence; retry retention at the next launch.
                stream.write(f'日志清理未完成，保留 {candidate.name}: {exc}\n')
    return path


def configure_session_logging(directory='.'):
    path = create_session_log(directory)
    logging.basicConfig(level=logging.INFO,
                        format='%(asctime)s %(levelname)s %(message)s',
                        datefmt='%Y-%m-%d %H:%M:%S',
                        filename=str(path), filemode='a', encoding='utf-8')
    for handler in logging.getLogger().handlers:
        if isinstance(handler, logging.FileHandler):
            if not any(isinstance(f, RoutineDiagnosticFilter) for f in handler.filters):
                handler.addFilter(RoutineDiagnosticFilter())
    logging.info('[LauncherLog] current session log=%s; keep=5', path)
    return path
