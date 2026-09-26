"""Replay native Next transition up to Start, preserving attribution scalars.

Exercises fixed Rate and already loaded SHP metadata only. Start, randomized
rates, SHP loading and normalized timing are outside this fixture.
"""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from tests.np2.test_airport_native import Engine
from tests.np2.test_attribution_native import ANIM, BIAS, Fixture, dword, run_fixtures

TYPE, NEXT = BIAS+0xE08000, BIAS+0xE09000


def fixture(engine, invoker, house):
    f = Fixture(f'Next invoker={invoker} house={house}',
                {'eax': TYPE, 'esi': ANIM, 'edi': 0, 'ebp': 0xFFFFFFFF})
    engine.code(f, 0x4247F3, 0x424925)
    f.put(TYPE+0x2C8, dword(NEXT))
    f.put(NEXT+0x2C0, dword(10))
    f.put(NEXT+0x2BC, dword(10))
    f.put(NEXT+0x2B0, dword(4))
    f.put(ANIM+0xC8, dword(TYPE))
    f.put(ANIM+0xD0, dword(invoker & 0xFFFFFFFF))
    f.put(ANIM+0x124, dword(house & 0xFFFFFFFF))
    f.put(ANIM+0x180, dword(0x12345678))
    f.put(BIAS+0xA8ED84, dword(100))
    f.x.jump(BIAS+0x4247F3)
    f.capture(BIAS+0x424925)
    for offset, expected in ((0xC8, NEXT), (0xD0, invoker), (0x124, house),
                              (0x180, 0x12345678), (0xC0, 4)):
        f.expect(ANIM+offset, expected)
    return f


if __name__ == '__main__':
    engine = Engine()
    run_fixtures([fixture(engine, invoker, house)
                  for invoker, house in ((41, 2), (41, -1), (-1, 0x12345678))])
