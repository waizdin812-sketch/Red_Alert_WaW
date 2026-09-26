"""Replay original UnInit and collection instructions to check deletion timing.

World notifications, Limbo and COM Release are observable test doubles. The
test proves the intervening queue behavior, not all possible death callbacks.
"""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from launcher_lib.core.patch.ini_auto_loading_payload import X86
from tests.np2.test_airport_native import Engine
from tests.np2.test_attribution_native import (
    BIAS, SOURCE, VTABLE, Fixture, dword, run_fixtures, RESULT, STACK,
)

QUEUE, QUEUE_VT, EVENTS = (BIAS+n for n in (0xE06000, 0xE07000, 0xE08000))


def fixture(engine, repeats):
    f = Fixture('UnInit calls=%d then collect' % repeats)
    for start, end in ((0x5F65F0, 0x5F6682), (0x5F6690, 0x5F669E), (0x725C70, 0x725D8F)):
        engine.code(f, start, end)
    f.put(SOURCE, dword(VTABLE))
    f.put(SOURCE+0x14, dword(1))  # Techno: execute the teardown helper call too
    f.put(SOURCE+0x90, dword(1))
    f.put(BIAS+0xB0F698, dword(QUEUE_VT, QUEUE, 8, 0x101, 0, 10))
    f.put(VTABLE+0xD4, dword(BIAS+0xD04000))
    f.put(VTABLE+0x44, dword(BIAS+0x5F6690))
    f.put(VTABLE+8, dword(BIAS+0xD04100))
    f.put(QUEUE_VT+0x10, dword(BIAS+0xD04200))
    # Counting stubs for Limbo, Release, KillPassengers and invalidation.
    for address, offset, pop in ((0xD04000, 0, 0), (0xD04100, 4, 4),
                                 (0x707CB0, 8, 4), (0x7258D0, 12, 0)):
        code = b'\xff\x05'+dword(EVENTS+offset)+b'\x31\xc0'
        code += b'\xc2'+pop.to_bytes(2, 'little') if pop else b'\xc3'
        f.put(BIAS+address, code)
    # Vector::FindIndex receives a pointer to the pointer being searched.
    find = X86(BIAS+0xD04200)
    find.emit(b'\x8b\x54\x24\x04\x8b\x12\x53\x56\x8b\x59\x10\x8b\x71\x04\x31\xc0')
    find.label('loop')
    find.emit(b'\x3b\xc3')
    find.branch(b'\x0f\x8d', 'missing')
    find.emit(b'\x39\x14\x86')
    find.branch(b'\x0f\x84', 'done')
    find.emit(b'\x40')
    find.branch(b'\xe9', 'loop')
    find.label('missing')
    find.emit(b'\x83\xc8\xff')
    find.label('done')
    find.emit(b'\x5e\x5b\xc2\x04\x00')
    f.put(BIAS+0xD04200, find.finish()[0])
    for _ in range(repeats):
        f.x.emit(b'\xb9'+dword(SOURCE))
        f.x.call(BIAS+0x5F65F0)
    # Snapshot BEFORE collecting: dead flag and queued pointer, no Release yet.
    for i, address in enumerate((SOURCE+0x90, BIAS+0xB0F6A8, QUEUE, EVENTS+4)):
        f.x.emit(b'\xa1'+dword(address)+b'\xa3'+dword(EVENTS+0x20+i*4))
    f.x.call(BIAS+0x725C70)
    f.capture(f.x.base_va+len(f.x.code))
    for address, expected in ((EVENTS, repeats), (EVENTS+4, 1),
                               (EVENTS+8, repeats), (EVENTS+12, repeats),
                               (EVENTS+0x20, 0), (EVENTS+0x24, repeats),
                               (EVENTS+0x28, SOURCE), (EVENTS+0x2C, 0),
                               (BIAS+0xB0F6A8, 0)):
        f.expect(address, expected)
    for offset, reg in ((0, 'edi'), (4, 'esi'), (8, 'ebp'), (16, 'ebx')):
        f.expect(RESULT+offset, f.registers[reg])
    f.expect(RESULT+12, STACK-4)
    return f


if __name__ == '__main__':
    engine = Engine()
    run_fixtures([fixture(engine, repeats) for repeats in (1, 2, 4)])
