"""Native CPU0 room estimate. Keep the existing integer UI/network contract."""
import ctypes
import logging
import math
import os
from pathlib import Path
import threading
import time
import statistics
from launcher_lib.utils.game_process import is_game_process_running
from contextlib import contextmanager


BENCHMARK_VERSION = 6
_PauseProbe = ctypes.CFUNCTYPE(ctypes.c_int)
SCORE_WINDOW_SECONDS = 0.15
# Fixed arithmetic means from docs/cpu_counts_20261024.json; do not recalibrate
# per player or round these to the two decimals shown in conversation.
BASELINE_COUNTS = (707 / 3, 14 / 3, 428 / 3)
_benchmark_lock = threading.Lock()


class CpuBenchmarkDeferred(RuntimeError):
    """A game is active; leave its CPU alone and retry later."""


class _NativeCounts(ctypes.Structure):
    _fields_ = [('version', ctypes.c_uint32), ('rounds', ctypes.c_uint32),
               ('counts', ctypes.c_uint64 * 9), ('elapsed', ctypes.c_double * 9),
               ('checksum', ctypes.c_uint64), ('processor', ctypes.c_uint32),
               ('reserved', ctypes.c_uint32)]


def native_library_path():
    # __file__ resolves under _MEIPASS in both onedir and onefile PyInstaller.
    arch = 'x64' if ctypes.sizeof(ctypes.c_void_p) == 8 else 'x86'
    return Path(__file__).resolve().parents[1] / 'native' / 'bin' / f'waw_cpu_bench_{arch}.dll'


def _load_native():
    if os.name != 'nt':
        raise RuntimeError('CPU0 benchmark requires Windows')
    path = native_library_path()
    if not path.is_file():
        raise RuntimeError(f'CPU benchmark DLL missing: {path}')
    # CDLL (not PyDLL) releases the GIL for the entire native benchmark.
    library = ctypes.CDLL(str(path))
    library.waw_cpu_benchmark_version.argtypes = []
    library.waw_cpu_benchmark_version.restype = ctypes.c_uint32
    if library.waw_cpu_benchmark_version() != BENCHMARK_VERSION:
        raise RuntimeError('CPU benchmark DLL version mismatch')
    library.waw_cpu_benchmark_counts.argtypes = [
        ctypes.c_uint32, ctypes.c_double, _PauseProbe, ctypes.POINTER(_NativeCounts)]
    library.waw_cpu_benchmark_counts.restype = ctypes.c_int
    return library


@contextmanager
def cpu0_affinity():
    if os.name != 'nt':
        raise RuntimeError('CPU0 benchmark requires Windows thread affinity')
    from ctypes import wintypes
    kernel = ctypes.WinDLL('kernel32', use_last_error=True)
    kernel.GetCurrentThread.argtypes = []
    kernel.GetCurrentThread.restype = wintypes.HANDLE
    kernel.SetThreadAffinityMask.argtypes = [wintypes.HANDLE, ctypes.c_size_t]
    kernel.SetThreadAffinityMask.restype = ctypes.c_size_t
    thread = kernel.GetCurrentThread()
    previous = kernel.SetThreadAffinityMask(thread, 1)
    if not previous:
        raise ctypes.WinError(ctypes.get_last_error())
    try:
        yield
    finally:
        if not kernel.SetThreadAffinityMask(thread, previous):
            raise ctypes.WinError(ctypes.get_last_error())


def score_from_counts(means):
    """Equal arithmetic weighting of the three fixed-window count ratios."""
    if len(means) != 3 or any(not math.isfinite(v) or v < 0 for v in means):
        raise ValueError('Expected three finite nonnegative average counts')
    score = 6000 * math.fsum(v / b for v, b in zip(means, BASELINE_COUNTS)) / 3
    return max(1, min(2147483647, int(score)))


def measure_cpu0_details(round_seconds=SCORE_WINDOW_SECONDS, cancel_event=None):
    """Median native throughput per task, normalized to a 150 ms equivalent."""
    if round_seconds != SCORE_WINDOW_SECONDS:
        raise ValueError('Scoring requires the fixed 150 ms window; use raw counts for diagnostics')
    result = measure_cpu0_counts(round_seconds, cancel_event=cancel_event)
    # Normalize full batches by measured work time; median rejects one-off stalls.
    normalized = [[count * round_seconds * 1000 / elapsed
                   for count, elapsed in zip(counts, times)]
                  for counts, times in zip(result['counts'], result['elapsed_ms'])]
    result['normalized_counts'] = normalized
    result['score_means'] = [statistics.median(row) for row in normalized]
    result.update(version=BENCHMARK_VERSION, rounds=result['rounds_per_task'],
                  score=score_from_counts(result['score_means']),
                  spread=[(max(row)-min(row))/mean if mean else 0
                          for row, mean in zip(result['counts'], result['means'])])
    return result


def measure_cpu0_score(cancel_event=None):
    result = measure_cpu0_details(cancel_event=cancel_event)
    return int(result['score'])


def measure_cpu0_counts(seconds=0.15, cancel_event=None):
    """Raw full batches and durations, including the deadline-crossing batch.

    This collection path does not use reference throughput or decide a score.
    """
    with _benchmark_lock:
        library = _load_native()
        function = library.waw_cpu_benchmark_counts
        function.argtypes = [ctypes.c_uint32, ctypes.c_double, _PauseProbe, ctypes.POINTER(_NativeCounts)]
        function.restype = ctypes.c_int
        result = _NativeCounts()
        next_probe = 0.0
        game_running = False
        errors = []
        def should_pause():
            nonlocal next_probe, game_running
            try:
                if cancel_event is not None and cancel_event.is_set():
                    return 1
                now = time.monotonic()
                if now >= next_probe:
                    game_running = is_game_process_running()
                    next_probe = now + 0.5
                return int(game_running)
            except Exception as exc:
                errors.append(exc)
                return 1
        pause = _PauseProbe(should_pause)
        status = function(ctypes.sizeof(result), seconds, pause, ctypes.byref(result))
        if errors:
            raise RuntimeError('Game process probe failed') from errors[0]
        if status == 5:
            raise CpuBenchmarkDeferred('Game running; CPU count measurement deferred')
        if status:
            errors = {1: 'invalid ABI or duration', 2: 'CPU0 unavailable',
                      3: 'native allocation/runtime failure', 4: 'affinity restore failed',
                      6: 'process scan failed'}
            raise RuntimeError(f'CPU count measurement failed: {errors.get(status, status)}')
        if (result.version != 2 or result.rounds != 3 or result.processor != 0
                or any(not math.isfinite(v) or v < seconds for v in result.elapsed)):
            raise RuntimeError('CPU count measurement returned invalid results')
        counts = [list(result.counts[k*3:k*3+3]) for k in range(3)]
        return dict(cpu=0, seconds_per_round=seconds, rounds_per_task=3,
                    counts=counts, means=[sum(row)/3 for row in counts],
                    elapsed_ms=[[1000*v for v in result.elapsed[k*3:k*3+3]]
                                for k in range(3)], checksum=result.checksum)
