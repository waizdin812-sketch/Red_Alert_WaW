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
