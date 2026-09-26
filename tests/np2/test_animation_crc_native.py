"""Exercise source-house CRC bridge using original engine CRC instructions."""
from pathlib import Path
import sys
import ctypes
import zlib

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from tests.np2.attribution_payload import build_animation_crc_bridge
from tests.np2.test_airport_native import Engine
from tests.np2.test_attribution_native import (
    ANIM, BIAS, BRIDGE, Fixture, RESULT, STACK, dword, run_fixtures,
)

CRC = BIAS+0xE08000


def fixture(engine, invoker, house, owner):
    f = Fixture(f'CRC invoker={invoker} house={house} owner={owner}',
                {'esi': ANIM, 'edi': CRC, 'ecx': CRC})
    engine.code(f, 0x4A1D50, 0x4A1D67)
    engine.code(f, 0x4A1DE0, 0x4A1FA9)
    # This table contains CRC constants, NOT addresses; do not relocate it.
    f.put(BIAS+0x81F7B4, engine.read(0x81F7B4, 0x81FBB4))
    f.prototype(BRIDGE, build_animation_crc_bridge(BRIDGE))
    f.put(ANIM+0xD0, dword(invoker & 0xFFFFFFFF))
    f.put(ANIM+0x124, dword(house & 0xFFFFFFFF))
    f.put(ANIM+0x180, dword(owner))
    f.put(CRC, dword(0, 0, 0, 0))
    f.x.emit(b'\x68'+dword(invoker & 0xFFFFFFFF))
    f.x.jump(BRIDGE)
    f.capture(BIAS+0x425448)
    original = dword(invoker & 0xFFFFFFFF)
    attributed = original + (dword(house & 0xFFFFFFFF) if invoker > 0 else b'')
    f.expect(CRC, ctypes.c_int32(zlib.crc32(attributed)).value)
    f.expect(CRC+4, 0)
    f.expect(RESULT+28, ctypes.c_int32(zlib.crc32(original)).value)
    f.expect(RESULT+12, STACK-4)
    for offset, reg in ((0, 'edi'), (4, 'esi'), (8, 'ebp'), (16, 'ebx')):
        f.expect(RESULT+offset, f.registers[reg])
    return f


if __name__ == '__main__':
    engine = Engine()
    run_fixtures([fixture(engine, invoker, house, owner) for invoker, house, owner in
                  ((-1, 0, 0), (-1, 0x12345678, 0), (0, 123, 0),
                   (41, 2, 0), (41, 3, 0), (41, 2, 0x12345678), (41, -1, 0))])
