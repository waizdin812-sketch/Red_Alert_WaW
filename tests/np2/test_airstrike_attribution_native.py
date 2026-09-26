"""Native execution tests for animation airstrike source selection prototypes."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from tests.np2.attribution_payload import (
    build_animation_creation_bridge, build_select_animation_source, build_resolve_invoker,
    build_animation_damage_bridge, build_resolve_house,
)
from tests.np2.test_attribution_native import (
    ANIM, ARGS, BIAS, BRIDGE, ENTRY, HOUSE, HOUSE_RESOLVER, HOUSE_TABLE, RESOLVER, TABLE, UNIT, VTABLE,
    Fixture, creation_fixture, dword, run_fixtures,
)
from launcher_lib.core.patch.ini_auto_loading_payload import X86

SELECTOR = BIAS+0xD06000
DESIGNATOR, AIRSTRIKE, DESIGNATOR_VT = (BIAS+n for n in (0xE0A000, 0xE0B000, 0xE0C000))


def setup(f, *, kind=2, linked=True, owner=True, alive=True, indexed=True,
          same_house=True, same_pointer=True):
    f.prototype(SELECTOR, build_select_animation_source(SELECTOR, RESOLVER))
    f.prototype(RESOLVER, build_resolve_invoker(RESOLVER))
    f.put(UNIT, dword(VTABLE))
    f.put(UNIT+0x10, dword(41))
    f.put(UNIT+0x21C, dword(HOUSE))
    f.put(UNIT+0x294, dword(AIRSTRIKE if linked else 0))
    f.put(VTABLE+0x2C, dword(BIAS+0xD03000))
    f.put(BIAS+0xD03000, b'\xb8'+dword(kind)+b'\xb9'+dword(99)+b'\xba'+dword(100)+b'\xc3')
    f.put(AIRSTRIKE+0x4C, dword(DESIGNATOR if owner else 0))
    f.put(DESIGNATOR, dword(DESIGNATOR_VT))
    f.put(DESIGNATOR+0x10, dword(73))
    f.put(DESIGNATOR+0x21C, dword(HOUSE if same_house else HOUSE+0x100))
    f.put(DESIGNATOR+0x90, dword(int(alive)))
    f.put(DESIGNATOR+0x6C, dword(100))
    f.put(DESIGNATOR_VT+0x2C, dword(BIAS+0xD03100))
    f.put(BIAS+0xD03100, b'\xb8'+dword(15)+b'\xc3')
    other = DESIGNATOR+0x400
    f.put(other, dword(DESIGNATOR_VT))
    f.put(other+0x10, dword(73))
    f.put(other+0x90, dword(1))
    f.put(other+0x6C, dword(100))
    f.put(TABLE, dword(73, DESIGNATOR if same_pointer else other))
    f.put(BIAS+0xB0E840, dword(TABLE, int(indexed)))
    return kind == 2 and linked and owner and alive and indexed and same_house and same_pointer


def selector_fixture(name, **kwargs):
    f = Fixture('airstrike selector '+name, {'eax': UNIT})
    valid = setup(f, **kwargs)
    f.x.call(SELECTOR)
    f.capture(ENTRY+len(f.x.code))
    f.expect_registers(eax=DESIGNATOR if valid else UNIT)
    return f


def bridge_fixture(alive):
    f = creation_fixture()
    f.name = 'impact records designator ID alive=%s' % alive
    setup(f, alive=alive)
    f.prototype(BRIDGE, build_animation_creation_bridge(BRIDGE, source_selector_va=SELECTOR))
    f.expected[ANIM+0xD0] = 73 if alive else 41
    return f


def after_aircraft_exit_fixture(designator_survives):
    f = bridge_fixture(True)
    f.name = 'damage after aircraft exits, designator survives=%s' % designator_survives
    damage_bridge = BIAS+0xD07000
    f.prototype(damage_bridge, build_animation_damage_bridge(damage_bridge, RESOLVER, HOUSE_RESOLVER))
    f.prototype(HOUSE_RESOLVER, build_resolve_house(HOUSE_RESOLVER))
    f.put(BIAS+0xA8022C, dword(HOUSE_TABLE))
    f.put(BIAS+0xA80238, dword(3))
    f.put(HOUSE_TABLE, dword(0, 0, HOUSE))
    f.put(BIAS+0x489280, b'\x8b\x44\x24\x04\xa3'+dword(ARGS+40)
          +b'\x8b\x44\x24\x10\xa3'+dword(ARGS+44)+b'\xc2\x10\x00')
    x = X86(BIAS+0x469C98)
    x.emit(b'\x9c\x60')
    x.emit(b'\xc6\x05'+dword(UNIT+0x90)+b'\0')
    x.emit(b'\xc6\x05'+dword(DESIGNATOR+0x90)+bytes((int(designator_survives),)))
    x.emit(b'\xbe'+dword(ANIM))
    for value in (0, 1, 0x9876, 0):
        x.emit(b'\x68'+dword(value))
    x.call(damage_bridge)
    x.emit(b'\x61\x9d')
    f.capture(x.base_va+len(x.code))
    f.put(x.base_va, x.finish()[0])
    f.expect(ARGS+40, DESIGNATOR if designator_survives else 0)
    f.expect(ARGS+44, HOUSE)
    return f


if __name__ == '__main__':
    cases = [selector_fixture(name, **kwargs) for name, kwargs in (
        ('valid', {}), ('ordinary aircraft', {'linked': False}),
        ('missing designator', {'owner': False}), ('dead designator', {'alive': False}),
        ('removed from index', {'indexed': False}), ('captured designator', {'same_house': False}),
        ('ID points elsewhere', {'same_pointer': False}), ('infantry', {'kind': 15}),
        ('targeted building', {'kind': 6}), ('vehicle', {'kind': 1}),
    )]
    cases += [bridge_fixture(alive) for alive in (False, True)]
    cases += [after_aircraft_exit_fixture(alive) for alive in (False, True)]
    run_fixtures(cases)
