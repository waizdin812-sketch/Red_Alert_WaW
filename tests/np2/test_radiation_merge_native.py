"""Replay actual same-cell RadSite Add, with lighting callbacks stubbed.

Documents how NPSE combines remaining levels and retains the original weapon;
does not implement attribution or simulate overlapping cells' damage selection.
"""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from tests.np2.test_airport_native import Engine
from tests.np2.test_attribution_native import BIAS, ENTRY, RESULT, STACK, Fixture, dword, run_fixtures

SITE, WEAPON, RULES, EVENTS = (BIAS+n for n in (0xE08000, 0xE09000, 0xE10000, 0xE0A000))


def fixture(engine, remaining, added, weapon):
    f = Fixture(f'radiation Add remaining={remaining} added={added} weapon={weapon}', {'ecx': SITE})
    for start, end in ((0x65B530, 0x65B57A), (0xB93360, 0xB9337F), (0x7C5F00, 0x7C5F3D)):
        engine.code(f, start, end)
    f.put(BIAS+0x822D80, engine.read(0x822D80, 0x822D84))
    f.put(SITE+0x4C, dword(500))
    f.put(SITE+0x6C, dword(100))
    f.put(SITE+0x70, dword(remaining))
    f.put(SITE+0x74, dword(WEAPON if weapon else 0))
    f.put(WEAPON+0x160, dword(3))
    f.put(BIAS+0x8871E0, dword(RULES))
    f.put(RULES+0x1804, dword(2))
    for address, counter in ((0x65BB50, EVENTS), (0x65B580, EVENTS+4)):
        f.put(BIAS+address, b'\xff\x05'+dword(counter)+b'\xc3')
    f.x.emit(b'\xdb\xe3\x68'+dword(added))
    f.x.call(BIAS+0x65B530)
    f.capture(ENTRY+len(f.x.code))
    level = 500*remaining//100+added
    for address, expected in ((SITE+0x4C, level), (SITE+0x6C, level*(3 if weapon else 2)),
                              (SITE+0x70, level*(3 if weapon else 2)),
                              (SITE+0x74, WEAPON if weapon else 0),
                              (EVENTS, 1), (EVENTS+4, 1), (RESULT+12, STACK-4)):
        f.expect(address, expected)
    for offset, reg in ((0, 'edi'), (4, 'esi'), (8, 'ebp'), (16, 'ebx')):
        f.expect(RESULT+offset, f.registers[reg])
    return f


if __name__ == '__main__':
    engine = Engine()
    run_fixtures([fixture(engine, remaining, added, weapon)
                  for weapon in (False, True) for remaining, added in ((100, 200), (25, 200), (0, 200))])
