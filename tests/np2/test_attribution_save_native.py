"""Replay native raw object Save/Load with a memory IStream test double.

Verifies same-sized animation records preserve the candidate scalar fields at
a different object address. Does not execute full Anim/House Load, swizzling,
object-index reconstruction, or complete game saves.
"""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from launcher_lib.core.patch.ini_auto_loading_payload import X86
from tests.np2.test_airport_native import Engine
from tests.np2.test_attribution_native import (
    ANIM, ARGS, BIAS, ENTRY, RESULT, SOURCE, STACK, VTABLE, Fixture, dword, run_fixtures,
)

STREAM, STREAM_VT, BUFFER = (BIAS+n for n in (0xE08000, 0xE09000, 0xE0A000))
SIZE = 0x1C8


def stream_method(address, write):
    x = X86(address)
    x.emit(b'\x56\x57')  # preserve ESI/EDI; parameters now at ESP+12 onwards
    x.emit(b'\x8b\x54\x24\x0c\x8b\x4c\x24\x14')  # stream, length
    x.emit(b'\x8b\x42\x04\x01\x4a\x04')  # offset, advance cursor
    x.emit(b'\x05'+dword(BUFFER))
    if write:
        x.emit(b'\x89\xc7\x8b\x74\x24\x10')  # destination stream, source buffer
    else:
        x.emit(b'\x89\xc6\x8b\x7c\x24\x10')
    x.emit(b'\xfc\xf3\xa4\x5f\x5e\x31\xc0\xc2\x10\x00')
    return x.finish()[0]


def fixture(engine, invoker, house):
    f = Fixture(f'raw animation roundtrip invoker={invoker} house={house}')
    engine.code(f, 0x410320, 0x410377)
    engine.code(f, 0x410380, 0x4103DA)
    f.put(ANIM, dword(VTABLE))
    f.put(ANIM+0xD0, dword(invoker & 0xFFFFFFFF))
    f.put(ANIM+0x124, dword(house & 0xFFFFFFFF))
    f.put(ANIM+0x180, dword(0x11223344))
    f.put(ANIM+0x1C, dword(17))
    f.put(SOURCE, dword(VTABLE))
    f.put(SOURCE+0x1C, dword(23))  # native Load keeps current reference count
    f.put(VTABLE+0x30, dword(BIAS+0xD03000))
    f.put(BIAS+0xD03000, b'\xb8'+dword(SIZE)+b'\xc3')
    f.put(STREAM, dword(STREAM_VT, 0))
    f.put(STREAM_VT+0xC, dword(BIAS+0xD03100, BIAS+0xD03200))
    f.put(BIAS+0xD03100, stream_method(BIAS+0xD03100, False))
    f.put(BIAS+0xD03200, stream_method(BIAS+0xD03200, True))
    f.put(BUFFER, b'\0'*(SIZE+4))
    # Swizzle registration records old/new object addresses, without resolving
    # any pointer fields. Both candidate attribution fields are plain integers.
    f.put(BIAS+0x6CF2C0, b'\x8b\x44\x24\x08\xa3'+dword(ARGS)
          +b'\x8b\x44\x24\x0c\xa3'+dword(ARGS+4)+b'\x31\xc0\xc2\x0c\x00')
    for value in (0, STREAM, ANIM):
        f.x.emit(b'\x68'+dword(value))
    f.x.call(BIAS+0x410320)
    f.x.emit(b'\xa1'+dword(STREAM+4)+b'\xa3'+dword(ARGS+8))
    f.x.emit(b'\xc7\x05'+dword(STREAM+4)+dword(0))
    for value in (STREAM, SOURCE):
        f.x.emit(b'\x68'+dword(value))
    f.x.call(BIAS+0x410380)
    f.capture(ENTRY+len(f.x.code))
    for address, expected in ((SOURCE+0xD0, invoker), (SOURCE+0x124, house),
                              (SOURCE+0x180, 0x11223344), (SOURCE+0x1C, 23),
                              (ARGS, ANIM), (ARGS+4, SOURCE), (ARGS+8, SIZE+4),
                              (STREAM+4, SIZE+4), (RESULT+12, STACK-4), (RESULT+28, 0)):
        f.expect(address, expected)
    for offset, reg in ((0, 'edi'), (4, 'esi'), (8, 'ebp'), (16, 'ebx')):
        f.expect(RESULT+offset, f.registers[reg])
    return f


if __name__ == '__main__':
    engine = Engine()
    run_fixtures([fixture(engine, invoker, house) for invoker, house in
                  ((41, 2), (41, -1), (-1, 0), (-1, 0x12345678))])
