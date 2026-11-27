"""Measure the existing pure geometry kernel, including snapshot construction."""
import ctypes
import statistics
import subprocess
from pathlib import Path
import time

HERE = Path(__file__).resolve().parent


class Snapshot(ctypes.Structure):
    _fields_ = [('coordinate_x', ctypes.c_int16), ('coordinate_y', ctypes.c_int16),
                ('origin_x', ctypes.c_int32), ('origin_y', ctypes.c_int32),
                ('lower_margin', ctypes.c_int32), ('upper_margin', ctypes.c_int32),
                ('upper_extent', ctypes.c_int32), ('adjust_enabled', ctypes.c_uint8),
                ('adjust', ctypes.c_int8)]


def main():
    library = HERE / 'build/libduohe_geometry_benchmark.so'
    subprocess.run(['g++', '-std=c++17', '-O2', '-Wall', '-Wextra', '-Werror',
                    '-shared', '-fPIC', '-pthread', '-I', str(HERE),
                    str(HERE / 'path_geometry_worker.cpp'), '-o', str(library)], check=True)
    dll = ctypes.CDLL(str(library))
    pointer = ctypes.POINTER(Snapshot)
    int_pointer = ctypes.POINTER(ctypes.c_int)
    dll.path_geometry_batch.argtypes = [pointer, ctypes.c_uint32, int_pointer]
    dll.path_geometry_parallel.argtypes = [pointer, ctypes.c_uint32, ctypes.c_uint32, int_pointer]
    dll.path_geometry_batch.restype = dll.path_geometry_parallel.restype = ctypes.c_int
    print('count,serial_kernel_us,parallel_kernel_us,snapshot_plus_parallel_us')
    for count in (256, 1024, 4096, 16384, 65536, 262144):
        source = (Snapshot * count)()
        output = (ctypes.c_int * count)()
        begin = time.perf_counter_ns()
        for i in range(count):
            source[i] = Snapshot(i % 128, (i // 128) % 128, 4, 4, 0, 20, 4, 1, i % 3 - 1)
        snapshot_us = (time.perf_counter_ns() - begin) / 1000
        serial, parallel = [], []
        for _ in range(7):
            start = time.perf_counter_ns()
            assert dll.path_geometry_batch(source, count, output) == 0
            serial.append((time.perf_counter_ns() - start) / 1000)
            start = time.perf_counter_ns()
            assert dll.path_geometry_parallel(source, count, 4, output) == 0
            parallel.append((time.perf_counter_ns() - start) / 1000)
        print(f'{count},{statistics.median(serial):.2f},{statistics.median(parallel):.2f},'
              f'{snapshot_us + statistics.median(parallel):.2f}')


if __name__ == '__main__':
    main()
