"""Compare NPSE radiation calculation with attribution bridge in actual x86.

RadSite ownership lookup and ReceiveDamage are test doubles. Factor selection,
x87 multiplication and engine integer conversion execute native instructions.
"""
from pathlib import Path
import struct
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from launcher_lib.core.patch.ini_auto_loading_payload import X86
from tests.np2.radiation_payload import build_radiation_damage_bridge
from tests.np2.attribution_payload import build_resolve_invoker, build_resolve_house
from tests.np2.test_airport_native import Engine
from tests.np2.test_attribution_native import (
    ANIM, ARGS, BIAS, BRIDGE, HOUSE, HOUSE_RESOLVER, HOUSE_TABLE,
    RESOLVER, RESULT, STACK, TABLE, UNIT, VTABLE, Fixture, dword, run_fixtures,
)

SITE, WEAPON, RULES, LOOKUP = (BIAS+n for n in (0xE08000, 0xE09000, 0xE10000, 0xD06000))


def fixture(engine, patched, weapon=True, site=True, indexed=True, alive=True, attributed=True, level=137):
    f = Fixture(f'radiation patch={patched} weapon={weapon} site={site} indexed={indexed} '
                f'alive={alive} attributed={attributed} level={level}',
                {'esi': ANIM, 'edi': SITE if site else 0, 'ebx': 0})
    engine.code(f, 0x7C5F00, 0x7C5F3D)
    f.put(BIAS+0x822D80, engine.read(0x822D80, 0x822D84))
    f.put(SITE+0x74, dword(WEAPON if weapon else 0))
    f.put(WEAPON+0x174, struct.pack('<d', 0.375))
    f.put(WEAPON+0x190, dword(0x11111111))
    f.put(BIAS+0x8871E0, dword(RULES))
    f.put(RULES+0x1818, struct.pack('<d', 0.2))
    f.put(RULES+0x1834, dword(0x22222222))
    f.put(ANIM, dword(VTABLE))
    f.put(VTABLE+0x16C, dword(BIAS+0xD04000))
    receiver = X86(BIAS+0xD04000)
    receiver.emit(b'\x89\x0d'+dword(ARGS+32))
    for i in range(7):
        receiver.emit(b'\x8b\x44\x24'+bytes((4+i*4,))+b'\xa3'+dword(ARGS+i*4))
    receiver.emit(b'\x8b\x54\x24\x04\x8b\x02\xa3'+dword(ARGS+28))
    receiver.emit(b'\xc7\x02'+dword(321)+b'\xb8'+dword(7)+b'\xc2\x1c\x00')
    f.put(receiver.base_va, receiver.finish()[0])
    if patched:
        # Provider contract only: persistent source storage is not implemented.
        f.put(LOOKUP, b'\xa3'+dword(ARGS+64)+b'\xb8'+dword(41 if attributed else 0)
              +b'\xba'+dword(2 if attributed else 0xFFFFFFFF)+b'\xc3')
        f.prototype(RESOLVER, build_resolve_invoker(RESOLVER))
        f.prototype(HOUSE_RESOLVER, build_resolve_house(HOUSE_RESOLVER))
        f.prototype(BRIDGE, build_radiation_damage_bridge(BRIDGE, LOOKUP, RESOLVER, HOUSE_RESOLVER))
        f.put(BIAS+0xB0E840, dword(TABLE, int(indexed)))
        f.put(TABLE, dword(41, UNIT))
        f.put(UNIT, dword(VTABLE))
        f.put(VTABLE+0x2C, dword(BIAS+0xD03000))
        f.put(BIAS+0xD03000, b'\xb8'+dword(15)+b'\xc3')
        f.put(UNIT+0x10, dword(41))
        f.put(UNIT+0x90, dword(int(alive)))
        f.put(UNIT+0x6C, dword(100))
        f.put(HOUSE+0x30, dword(2))
        f.put(HOUSE_TABLE, dword(0, 0, HOUSE))
        f.put(BIAS+0xA8022C, dword(HOUSE_TABLE))
        f.put(BIAS+0xA80238, dword(3))
        entry = BRIDGE
        f.expect(ARGS+64, SITE if site else 0)
    else:
        engine.code(f, 0xB93248, 0xB9327D)
        engine.code(f, 0x4DA60F, 0x4DA62F)
        entry = BIAS+0xB93248
    f.put(ARGS+80, dword(level))
    f.x.emit(b'\xdb\xe3\xdb\x05'+dword(ARGS+80))  # fninit; fild level
    f.x.jump(entry)
    f.capture(BIAS+0x4DA62F)
    specific = site and weapon
    expected = (STACK+0x10, 0, 0x11111111 if specific else 0x22222222,
                UNIT if patched and site and attributed and indexed and alive else 0, 0, 1,
                HOUSE if patched and site and attributed else 0)
    for i, value in enumerate(expected):
        f.expect(ARGS+i*4, value)
    f.expect(ARGS+28, int(level*(0.375 if specific else 0.2)))
    f.expect(ARGS+32, ANIM)
    f.expect(STACK+0x10, 321)  # actual original local mutated by ReceiveDamage
    f.expect(RESULT+12, STACK-4)
    f.expect(RESULT+28, 7)
    for offset, reg in ((4, 'esi'), (8, 'ebp'), (16, 'ebx')):
        f.expect(RESULT+offset, f.registers[reg])
    return f


if __name__ == '__main__':
    engine = Engine()
    cases = [fixture(engine, patched, **options) for patched in (False, True) for options in
             ({}, {'weapon': False}, {'site': False}, {'level': 1}, {'level': 500})]
    cases += [fixture(engine, True, **options) for options in
              ({'indexed': False}, {'alive': False}, {'attributed': False})]
    run_fixtures(cases)
