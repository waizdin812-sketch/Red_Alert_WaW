"""Synthetic worker timing including contiguous copy, not a game speedup."""
import ctypes
import json
import random
import statistics
import time
from pathlib import Path
import pefile
from test_distance_worker import Vector,Distance
HERE=Path(__file__).resolve().parent
def main():
    dll=ctypes.CDLL(str(HERE/'build/libduohe_distance.so'))
    dll.distance_batch.argtypes=[ctypes.POINTER(Vector),ctypes.c_size_t,ctypes.c_uint16,
        ctypes.POINTER(ctypes.c_uint32),ctypes.c_uint32,ctypes.POINTER(Distance)]
    pe=pefile.PE(str(HERE.parents[1]/'gamemd.exe'))
    table=(ctypes.c_uint32*16384).from_buffer_copy(pe.get_data(0x4650BC,65536))
    results=[]
    rng=random.Random(5901)
    try:
        for count in (32,128,512,2048,8192,16384):
            source=(Vector*count)(*(Vector(i*31,i*17,-i*11) for i in range(count)))
            copied=(Vector*count)()
            out=(Distance*count)()
            samples={1:[],4:[]}
            for lanes in samples:
                assert dll.distance_batch(source,count,0xE7F,table,lanes,out)==0
            expected=bytes(out)
            for _ in range(51):
                order=[1,4]; rng.shuffle(order)
                for lanes in order:
                    start=time.perf_counter_ns()
                    ctypes.memmove(copied,source,ctypes.sizeof(source))
                    assert dll.distance_batch(copied,count,0xE7F,table,lanes,out)==0
                    elapsed=time.perf_counter_ns()-start
                    assert bytes(out)==expected
                    samples[lanes].append(elapsed/1000)
            results.append({'count':count,'microseconds':{str(k):{
                'median':statistics.median(v),'min':min(v),'max':max(v)} for k,v in samples.items()}})
    finally: dll.distance_shutdown()
    report={'scope':'Linux distance kernel plus contiguous snapshot copy',
        'limitations':['Not original-engine timing; not game speedup.',
                       'Excludes object gathering, hooks, cache lookup and main-thread FP state replay.'],
        'results':results}
    (HERE/'distance_benchmark.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report,indent=2))
if __name__=='__main__': main()
