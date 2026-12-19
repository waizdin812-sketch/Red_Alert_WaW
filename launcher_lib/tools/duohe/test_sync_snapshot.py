"""Compare a candidate worker kernel with current executable instructions.

Only the first three synchronization loops are under test. This does not
emulate a game or establish that synchronization is a runtime bottleneck.
"""
import hashlib
import random
import struct
import ctypes
import subprocess
from pathlib import Path

import pefile
import pytest
from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_MEM_WRITE
from unicorn.x86_const import UC_X86_REG_ESP, UC_X86_REG_ECX, UC_X86_REG_EAX

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SHA = '6106557fab93c9be51e8d160a76d09be0befaa2c929e23ef94f81232b062fdc5'


class OriginalEngine:
    def __init__(self):
        raw = (ROOT / 'gamemd.exe').read_bytes()
        assert hashlib.sha256(raw).hexdigest() == SHA, 'Reaudit changed executable first'
        pe = pefile.PE(data=raw)
        self.uc = Uc(UC_ARCH_X86, UC_MODE_32)
        self.uc.mem_map(0x400000, 0xA00000)
        for section in pe.sections:
            self.uc.mem_write(0x400000 + section.VirtualAddress, section.get_data())
        self.uc.mem_map(0x2000000, 0x400000)
        self.uc.mem_map(0x3000000, 0x10000)
        self.writes = []
        self.uc.hook_add(UC_HOOK_MEM_WRITE,
            lambda uc, access, address, size, value, user: self.writes.append((address, size)))

    def facing(self, fields, frame):
        uc = self.uc
        uc.mem_write(0x2000000, struct.pack('<IIiiiH2x', *fields))
        uc.mem_write(0xA8ED84, struct.pack('<I', frame & 0xFFFFFFFF))
        uc.mem_write(0x3008000, struct.pack('<II', 0x300F000, 0x2000100))
        uc.reg_write(UC_X86_REG_ESP, 0x3008000)
        uc.reg_write(UC_X86_REG_ECX, 0x2000000)
        self.writes.clear()
        uc.emu_start(0x4C93D0, 0x300F000, count=1000)
        assert uc.reg_read(UC_X86_REG_ESP) == 0x3008008
        assert all(0x3000000 <= a < 0x3010000 or a == 0x2000100 for a, _ in self.writes)
        return struct.unpack('<I', uc.mem_read(0x2000100, 4))[0]

    def sync_prefix(self, groups, frame):
        uc = self.uc
        uc.mem_write(0xA8ED84, struct.pack('<I', frame & 0xFFFFFFFF))
        address = 0x2010000
        for group_index, (items, (array, count)) in enumerate(zip(groups, [
            (0xA83DEC, 0xA83DF8), (0x8B410C, 0x8B4118), (0xA8EB44, 0xA8EB50)])):
            pointers = 0x2000000 + group_index * 0x4000
            uc.mem_write(array, struct.pack('<I', pointers))
            uc.mem_write(count, struct.pack('<I', len(items)))
            for index, (x, y, primary, secondary) in enumerate(items):
                uc.mem_write(pointers + 4 * index, struct.pack('<I', address))
                uc.mem_write(address + 0x9C, struct.pack('<iii', x, y, 0))
                uc.mem_write(address + 0x388, struct.pack('<IIiiiH2x', *primary))
                uc.mem_write(address + 0x3A0, struct.pack('<IIiiiH2x', *secondary))
                address += 0x800
        uc.reg_write(UC_X86_REG_ESP, 0x3008000)
        self.writes.clear()
        uc.emu_start(0x64DAB0, 0x64DCB3, count=2000000)
        assert all(0x3000000 <= a < 0x3010000 or a == 0xAC51FC for a, _ in self.writes)
        return struct.unpack('<I', uc.mem_read(0xAC51FC, 4))[0]


@pytest.fixture(scope='module')
def original():
    return OriginalEngine()


def test_facing_snapshot_matches_original_x86(original):
    from sync_snapshot import facing_value
    randomizer = random.Random(3595901)
    cases = [(0x12348000, 0, -1, 0, 5, 1),
             (100, 0, 1, 0, 0, 3), (65530, 3, 99, 0, 50, 7)]
    for _ in range(800):
        cases.append((randomizer.getrandbits(32), randomizer.getrandbits(32),
                      randomizer.choice([-1, 0, 99, 101, 0x7FFFFFF0]), 0,
                      randomizer.choice([0, -1, 1, 5, 500, 0x7FFFFFFF]),
                      randomizer.choice([0, 1, 2, 7, 128, 32767, 32768, 65535])))
    for fields in cases:
        for frame in (100, 0x7FFFFFFF, 0x80000000):
            assert facing_value(fields, frame) == original.facing(fields, frame), (fields, frame)


def test_three_loop_snapshot_matches_original_order_and_overflow(original):
    from sync_snapshot import checksum_prefix
    randomizer = random.Random(11235901)
    for lengths in [(0, 0, 0), (1, 0, 0), (0, 1, 0), (0, 0, 1), (27, 33, 29)]:
        groups = []
        for length in lengths:
            items = []
            for _ in range(length):
                x, y = [randomizer.randint(-2147483648, 2147483647) for _ in range(2)]
                faces = [(randomizer.getrandbits(32), randomizer.getrandbits(32),
                          randomizer.choice([-1, 50, 120]), 0,
                          randomizer.choice([0, 3, 500]), randomizer.choice([0, 1, 127]))
                         for _ in range(2)]
                items.append((x, y, *faces))
            groups.append(items)
        assert checksum_prefix(groups, 100) == original.sync_prefix(groups, 100)


class Facing(ctypes.Structure):
    _fields_ = [('target', ctypes.c_uint32), ('initial', ctypes.c_uint32),
                ('start', ctypes.c_int32), ('unused', ctypes.c_int32),
                ('duration', ctypes.c_int32), ('speed', ctypes.c_uint16),
                ('padding', ctypes.c_uint16)]


class Snapshot(ctypes.Structure):
    _fields_ = [('x', ctypes.c_int32), ('y', ctypes.c_int32),
                ('primary', Facing), ('secondary', Facing), ('has_secondary', ctypes.c_uint32)]


def as_native(groups):
    rows = [Snapshot(x, y, Facing(*primary, 0), Facing(*secondary, 0), index == 1)
            for index, group in enumerate(groups) for x, y, primary, secondary in group]
    return (Snapshot * len(rows))(*rows)


@pytest.fixture(scope='module')
def native():
    source = HERE / 'sync_worker.cpp'
    assert source.exists(), 'Native snapshot worker has not been implemented'
    build = HERE / 'build'
    build.mkdir(exist_ok=True)
    library = build / 'libduohe_sync.so'
    subprocess.run(['g++', '-std=c++17', '-O2', '-Wall', '-Wextra', '-Werror',
                    '-shared', '-fPIC', '-pthread',
                    str(source), '-o', str(library)], check=True)
    dll = ctypes.CDLL(str(library))
    dll.sync_compute.argtypes = [ctypes.POINTER(Snapshot), ctypes.c_size_t,
                                ctypes.c_uint32, ctypes.c_uint32, ctypes.POINTER(ctypes.c_uint32)]
    dll.sync_compute.restype = ctypes.c_int
    dll.sync_workers_used.restype = ctypes.c_uint32
    yield dll
    if hasattr(dll, 'sync_shutdown'):
        dll.sync_shutdown()


def test_native_worker_pool_matches_engine_and_reuses_safely(native, original):
    # Changing worker count must not change checksum, including empty batches.
    rng = random.Random(5901)
    for lengths in [(0, 0, 0), (1, 1, 1), (35, 50, 61), (2, 0, 3)]:
        groups = [[(rng.randint(-2147483648, 2147483647), rng.randint(-2147483648, 2147483647),
                    (rng.getrandbits(32), rng.getrandbits(32), -1, 0, 5, 3),
                    (rng.getrandbits(32), rng.getrandbits(32), 3, 0, 120, 128))
                   for _ in range(length)] for length in lengths]
        expected = original.sync_prefix(groups, 100)
        rows = as_native(groups)
        for workers in (1, 4, 2, 4, 1):
            result = ctypes.c_uint32()
            assert native.sync_compute(rows, len(rows), 100, workers, ctypes.byref(result)) == 0
            assert result.value == expected
            if len(rows) >= 4:
                assert native.sync_workers_used() == workers
    result = ctypes.c_uint32(123)
    assert native.sync_compute(None, 1, 100, 4, ctypes.byref(result)) != 0
    assert result.value == 123


def test_native_facing_edges_match_machine_code(native, original):
    rng = random.Random(59011123)
    for _ in range(300):
        face = (rng.getrandbits(32), rng.getrandbits(32),
                rng.choice([-1, 0, 99, 101, 0x7FFFFFF0]), 0,
                rng.choice([0, -1, 1, 5, 500, 0x7FFFFFFF]),
                rng.choice([0, 1, 2, 127, 32767, 32768, 65535]))
        tick = rng.choice([100, 0x7FFFFFFF, 0x80000000])
        groups = [[(rng.randint(-2147483648, 2147483647),
                    rng.randint(-2147483648, 2147483647), face, face)] for _ in range(3)]
        rows = as_native(groups)
        output = ctypes.c_uint32()
        assert native.sync_compute(rows, len(rows), tick, 3, ctypes.byref(output)) == 0
        assert output.value == original.sync_prefix(groups, tick)


def test_concurrent_calls_do_not_mix_snapshot_batches(native):
    from concurrent.futures import ThreadPoolExecutor
    from sync_snapshot import checksum_prefix
    groups = [[(i * 17, -i * 31, (i * 997, i * 3, -1, 0, 5, 3),
                (i * 119, i * 7, 50, 0, 100, 7)) for i in range(75)] for _ in range(3)]
    def run(tick):
        rows = as_native(groups)
        result = ctypes.c_uint32()
        assert native.sync_compute(rows, len(rows), tick, 4, ctypes.byref(result)) == 0
        return tick, result.value
    with ThreadPoolExecutor(max_workers=3) as executor:
        for tick, actual in executor.map(run, range(60, 110)):
            assert actual == checksum_prefix(groups, tick)


def test_explicit_shutdown_and_restart(native):
    assert hasattr(native, 'sync_initialize'), 'Explicit initialization must be available outside DllMain'
    assert hasattr(native, 'sync_shutdown'), 'Explicit shutdown must join workers outside DllMain'
    rows = as_native([[(100, 200, (0, 0, -1, 0, 0, 0), (0, 0, -1, 0, 0, 0))] * 8, [], []])
    for _ in range(3):
        assert native.sync_initialize() == 0
        result = ctypes.c_uint32()
        assert native.sync_compute(rows, len(rows), 100, 4, ctypes.byref(result)) == 0
        assert result.value == 334236150
        native.sync_shutdown()
        native.sync_shutdown()
