"""Synthetic candidate-kernel timings, explicitly not whole-game speedups."""
import ctypes
import json
import random
import statistics
import time
from pathlib import Path
from test_sync_snapshot import Snapshot, Facing

HERE = Path(__file__).resolve().parent


def main():
    library = HERE / 'build/libduohe_sync.so'
    dll = ctypes.CDLL(str(library))
    dll.sync_compute.argtypes = [ctypes.POINTER(Snapshot), ctypes.c_size_t,
                                ctypes.c_uint32, ctypes.c_uint32, ctypes.POINTER(ctypes.c_uint32)]
    output = ctypes.c_uint32()
    results = []
    rng = random.Random(5901)
    for count in (1000, 10000, 100000):
        source = (Snapshot * count)(*[Snapshot(i * 17, i * 31,
            Facing(i * 997 & 65535, i * 271 & 65535, -1, 0, 5, 3, 0),
            Facing(i * 313 & 65535, i * 193 & 65535, -1, 0, 7, 7, 0), i % 2)
            for i in range(count)])
        copied = (Snapshot * count)()
        samples = {n: [] for n in (1, 2, 4)}
        # Warm up persistent workers, allocation and code pages equally.
        for workers in (1, 2, 4):
            assert dll.sync_compute(source, count, 100, workers, ctypes.byref(output)) == 0
        expected = output.value
        for _ in range(31):
            order = [1, 2, 4]
            rng.shuffle(order)
            for workers in order:
                start = time.perf_counter_ns()
                ctypes.memmove(copied, source, ctypes.sizeof(source))
                assert dll.sync_compute(copied, count, 100, workers, ctypes.byref(output)) == 0
                elapsed = time.perf_counter_ns() - start
                assert output.value == expected
                samples[workers].append(elapsed / 1000)
        results.append({'objects': count, 'snapshot_bytes': ctypes.sizeof(source),
            'timings_us': {str(n): {'median': statistics.median(v),
                                   'min': min(v), 'max': max(v)} for n, v in samples.items()}})
    report = {'status': 'candidate-only-not-integrated',
        'scope': 'Linux native computation plus contiguous snapshot copy; no game object gathering or hook overhead',
        'limitations': ['Synthetic inputs; no actual game speedup established.',
                        'First three checksum loops only; simulation and RNG remain serial.',
                        'The game may have far fewer objects or spend little time in this function.'],
        'results': results}
    (HERE / 'sync_benchmark.json').write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps(report, indent=2))
    dll.sync_shutdown()


if __name__ == '__main__':
    main()
