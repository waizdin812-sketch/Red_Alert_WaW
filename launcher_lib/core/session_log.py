"""Write the current launcher session to a single diagnostic file."""
import logging
from pathlib import Path
import re
import threading
import time

_LEGACY_SESSION_NAME = re.compile(r'^报错文档_\d{8}_\d{6}_\d{6}_\d+(?:_\d+)?\.txt$')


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


def create_session_log(directory='.'):
    directory = Path(directory).resolve()
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / '报错文档.txt'
    with path.open('w', encoding='utf-8') as stream:
        for candidate in directory.glob('报错文档_*.txt'):
            if not _LEGACY_SESSION_NAME.fullmatch(candidate.name) or not candidate.is_file():
                continue
            try:
                candidate.unlink(missing_ok=True)
            except OSError as exc:
                # Windows may still have this older session open. Retry on next launch.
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
    logging.info('[LauncherLog] current session log=%s', path)
    return path
