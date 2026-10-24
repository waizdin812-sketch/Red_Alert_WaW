"""CPU0-only room benchmark; affinity applies to the calling worker only."""
import ctypes
import math
import os
import time
from contextlib import contextmanager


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


def measure_cpu0_score():
    with cpu0_affinity():
        start = time.perf_counter()
        count = 0
        while time.perf_counter() - start < 0.25:
            count += 1
            math.sqrt((count % 10000) + 0.5)
        elapsed = max(time.perf_counter() - start, 0.001)
        return max(1, int(count / elapsed / 1000))
