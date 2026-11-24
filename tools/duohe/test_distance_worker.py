"""Distance worker must preserve the game's table sqrt and x87 rounding."""
import ctypes
from pathlib import Path
import random
import struct
import subprocess
import pefile
import pytest
from unicorn.x86_const import UC_X86_REG_ESP, UC_X86_REG_ECX, UC_X86_REG_EAX, UC_X86_REG_EDX, UC_X86_REG_FPCW
from test_sync_snapshot import OriginalEngine

HERE = Path(__file__).resolve().parent

class Vector(ctypes.Structure):
    _fields_ = [('x', ctypes.c_int32), ('y', ctypes.c_int32), ('z', ctypes.c_int32)]

class Distance(ctypes.Structure):
    _fields_ = [('low', ctypes.c_uint32), ('high', ctypes.c_uint32), ('sqrt_bits', ctypes.c_uint32)]

def original_distance(original, xyz, control):
    uc = original.uc
    uc.mem_write(0x2000000, struct.pack('<iii', *xyz))
    uc.mem_write(0x3008000, struct.pack('<I', 0x300F000))
    uc.reg_write(UC_X86_REG_ESP, 0x3008000)
    uc.reg_write(UC_X86_REG_ECX, 0x2000000)
    uc.reg_write(UC_X86_REG_FPCW, control)
    uc.emu_start(0x41C380, 0x300F000, count=1000)
    assert uc.reg_read(UC_X86_REG_ESP) == 0x3008004
    return (uc.reg_read(UC_X86_REG_EAX), uc.reg_read(UC_X86_REG_EDX))

@pytest.fixture(scope='module')
def worker():
    source = HERE / 'distance_worker.cpp'
    assert source.exists(), 'Distance batch worker not implemented'
    library = HERE / 'build/libduohe_distance.so'
    subprocess.run(['g++', '-std=c++17', '-O2', '-Wall', '-Wextra', '-Werror',
                    '-shared', '-fPIC', '-pthread', str(source), '-o', str(library)], check=True)
    dll = ctypes.CDLL(str(library))
    dll.distance_batch.argtypes = [ctypes.POINTER(Vector), ctypes.c_size_t, ctypes.c_uint16,
                                  ctypes.POINTER(ctypes.c_uint32), ctypes.c_uint32, ctypes.POINTER(Distance)]
    dll.distance_batch.restype = ctypes.c_int
    yield dll
    dll.distance_shutdown()

def test_distance_batch_matches_game_x87_for_every_rounding_mode(worker):
    original = OriginalEngine()
    pe = pefile.PE(str(HERE.parents[1] / 'gamemd.exe'))
    table = (ctypes.c_uint32 * 16384).from_buffer_copy(pe.get_data(0x4650BC, 65536))
    rng = random.Random(489470)
    cases = [(0,0,0),(3,4,0),(1,1,1),(0,0,2147483647),(-2147483648,)*3,
             (123456,234567,345678),(85,0,0),(65535,65535,65535)]
    cases += [tuple(rng.randint(-2147483648,2147483647) for _ in range(3)) for _ in range(300)]
    inputs = (Vector * len(cases))(*(Vector(*v) for v in cases))
    output = (Distance * len(cases))()
    for control in (0x7F,0x47F,0x87F,0xC7F,0x27F,0x67F,0xA7F,0xE7F,0x37F,0x77F,0xB7F,0xF7F):
        expected = [original_distance(original,v,control) for v in cases]
        for threads in (1,2,4,8):
            assert worker.distance_batch(inputs,len(cases),control,table,threads,output)==0
            assert [(v.low,v.high) for v in output]==expected
            assert worker.distance_workers_used()==threads

def test_distance_rejects_invalid_batches_and_restarts(worker):
    value = Distance(123,456,789)
    assert worker.distance_batch(None,1,0xE7F,None,4,ctypes.byref(value)) != 0
    assert (value.low,value.high,value.sqrt_bits)==(123,456,789)
    worker.distance_shutdown()
    assert worker.distance_batch(None,0,0xE7F,None,4,None)==0

