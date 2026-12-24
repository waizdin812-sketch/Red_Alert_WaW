"""Low-overhead timing for slow launcher interaction stages."""

import logging
import time
from functools import wraps


def report_slow_stage(stage, elapsed_seconds, threshold=0.1):
    """Log elapsed time for a named stage without including user data."""
    if elapsed_seconds >= threshold:
        logging.warning(
            '[performance] stage=%s elapsed=%.1f ms',
            stage,
            elapsed_seconds * 1000,
        )


def slow_stage(stage, threshold=0.1):
    """Measure a synchronous call and report it only when it is slow."""
    def decorate(function):
        @wraps(function)
        def measured(*args, **kwargs):
            started = time.perf_counter()
            try:
                return function(*args, **kwargs)
            finally:
                report_slow_stage(stage, time.perf_counter() - started, threshold)

        return measured

    return decorate


def report_ui_stall(seconds, frame):
    """Record Python call sites only, without locals, arguments or source text."""
    import os
    sites = []
    while frame is not None and len(sites) < 16:
        code = frame.f_code
        sites.append(f'{os.path.basename(code.co_filename)}:{frame.f_lineno} {code.co_name}')
        frame = frame.f_back
    logging.warning('[performance] UI stalled %.1fs, stack=%s', seconds, ' <- '.join(sites))


def monitor_ui_responsiveness(app):
    """Log once per stalled Qt event loop, even if the window never recovers."""
    import sys
    import threading
    from PyQt5.QtCore import QTimer
    gui_thread = threading.get_ident()
    stopped = threading.Event()
    last_tick = time.monotonic()

    def tick():
        nonlocal last_tick
        last_tick = time.monotonic()

    def watch():
        reported = None
        while not stopped.wait(1):
            stamp = last_tick
            delay = time.monotonic() - stamp
            if delay >= 5 and stamp != reported:
                reported = stamp
                report_ui_stall(delay, sys._current_frames().get(gui_thread))

    timer = QTimer(app)
    timer.timeout.connect(tick)
    timer.start(1000)
    app.aboutToQuit.connect(stopped.set)
    threading.Thread(target=watch, name='LauncherUIWatch', daemon=True).start()
