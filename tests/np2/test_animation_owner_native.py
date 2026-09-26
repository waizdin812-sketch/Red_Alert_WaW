"""Replay native MakeInfantry owner selection, showing Owner is mutable.

Only the selection block is executed; house type lookup returns a fixture ID.
No infantry is created. This is evidence against using Owner as an immutable
invoker-house record, not a game compatibility test or a fix.
"""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from tests.np2.test_airport_native import Engine
from tests.np2.test_attribution_native import (
    ANIM, ARGS, BIAS, BRIDGE, HOUSE_RESOLVER, RESOLVER, Fixture, dword, run_fixtures,
)
from tests.np2.attribution_payload import (
    build_animation_damage_bridge, build_resolve_house, build_resolve_invoker,
)
from launcher_lib.core.patch.ini_auto_loading_payload import X86

HOUSE, FALLBACK, HOUSE_TYPE, HOUSES = (BIAS+n for n in
                                      (0xE06000, 0xE07000, 0xE08000, 0xE09000))


def fixture(engine, owner, defeated, damage=False):
    f = Fixture(f'animation owner={owner:#x} defeated={defeated} damage={damage}', {'esi': ANIM})
    engine.code(f, 0x424988, 0x4249EC)
    f.put(ANIM+0x180, dword(owner))
    f.put(HOUSE+0x1F5, bytes((int(defeated),)))
    f.put(FALLBACK+0x34, dword(HOUSE_TYPE))
    f.put(HOUSE_TYPE+0xBC, dword(7))
    f.put(HOUSES, dword(FALLBACK))
    f.put(BIAS+0xA8022C, dword(HOUSES))
    f.put(BIAS+0xA80238, dword(1))
    f.put(BIAS+0x6A46D0, b'\xb8'+dword(7)+b'\xc3')
    f.capture(BIAS+0x4249EC)
    f.capture(BIAS+0x424B0A)
    if damage:
        # After executing native owner reassignment, invoke the candidate damage
        # bridge. The invoker is no longer indexed; only its recorded house is
        # available. Mutable Owner must never become the damage source house.
        f.put(ANIM+0xD0, dword(41))
        f.put(ANIM+0x124, dword(1))
        f.put(HOUSE+0x30, dword(1))
        f.put(FALLBACK+0x30, dword(0))
        f.put(HOUSES, dword(FALLBACK, HOUSE))
        f.put(BIAS+0xA80238, dword(2))
        f.put(BIAS+0xB0E840, dword(0, 0))
        f.prototype(RESOLVER, build_resolve_invoker(RESOLVER))
        f.prototype(HOUSE_RESOLVER, build_resolve_house(HOUSE_RESOLVER))
        f.prototype(BRIDGE, build_animation_damage_bridge(BRIDGE, RESOLVER, HOUSE_RESOLVER))
        f.put(BIAS+0x489280, b'\x8b\x44\x24\x10\xa3'+dword(ARGS)+b'\xc2\x10\x00')
        resume = X86(BIAS+0xD06000)
        for arg in (0, 1, 0x9876, 0):
            resume.emit(b'\x68'+dword(arg))
        resume.call(BRIDGE)
        f.capture(resume.base_va+len(resume.code))
        f.put(resume.base_va, resume.finish()[0])
        jump = X86(BIAS+0x4249EC)
        jump.jump(resume.base_va)
        f.put(jump.base_va, jump.finish()[0])
        f.expect(ARGS, HOUSE)
    f.x.jump(BIAS+0x424988)
    f.expect(ANIM+0x180, HOUSE if owner and not defeated else FALLBACK)
    return f


if __name__ == '__main__':
    engine = Engine()
    cases = [fixture(engine, owner, defeated)
             for owner, defeated in ((HOUSE, False), (HOUSE, True), (0, False))]
    cases += [fixture(engine, HOUSE, defeated, damage=True) for defeated in (False, True)]
    run_fixtures(cases)
