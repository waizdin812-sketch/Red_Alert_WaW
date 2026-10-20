"""Execute the current EXE's damage routine in isolated x86 emulation.

No Windows process is launched, no target code is patched, and no game files
are written. Synthetic in-memory Rules/Warhead fixtures make inputs explicit.
"""
import hashlib
import json
from pathlib import Path
import struct
from random import Random

import pefile
from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE
from unicorn.x86_const import UC_X86_REG_EAX, UC_X86_REG_ECX, UC_X86_REG_EDX, UC_X86_REG_ESP, UC_X86_REG_FPCW

from zizouqi.assets import ROOT
from zizouqi.weapons import total_damage


class DamageProbe:
    def __init__(self, path):
        self.raw = Path(path).read_bytes()
        if hashlib.sha256(self.raw).hexdigest() != '0dfbfdcb8404f5c43f8689c600f6231adf133399b7d7601d37dda26405a5edba':
            raise ValueError('Unverified EXE build; re-establish damage routine addresses before emulation')
        pe = pefile.PE(data=self.raw)
        self.emulator = Uc(UC_ARCH_X86, UC_MODE_32)
        self.emulator.reg_write(UC_X86_REG_FPCW, 0xE7F)
        image = pe.get_memory_mapped_image()
        base = pe.OPTIONAL_HEADER.ImageBase
        self.emulator.mem_map(base, (len(image)+4095)//4096*4096)
        self.emulator.mem_write(base, image)
        self.emulator.mem_map(0x20000000, 0x20000)
        self.emulator.mem_map(0x30000000, 0x20000)
        self.emulator.mem_map(0x10000000, 0x1000)
        self.write(0xA8B230, '<I', 0x20000000)
        self.write(0x8871E0, '<I', 0x20001000)
        self.trace = []
        self.emulator.hook_add(UC_HOOK_CODE, self._instruction)

    def _instruction(self, emulator, address, size, user_data):
        self.trace.append(hex(address))

    def write(self, address, fmt, *values):
        self.emulator.mem_write(address, struct.pack(fmt, *values))

    def run(self, damage, armor, distance=0, verses=None, spread=0, at_max=1, maximum=10000):
        verses = verses or [1.0]*28
        if not 0 <= armor < len(verses):
            raise ValueError('armor outside fixture')
        wh = 0x20003000
        self.write(0x20001000+0x16C8, '<i', maximum)
        for index, value in enumerate(verses[:11]):
            self.write(wh+0xA0+index*8, '<d', value)
        self.write(wh+0x1FC, '<I', 0x20004000)
        for index, value in enumerate(verses[11:]):
            self.write(0x20004000+index*8, '<d', value)
        self.write(wh+0x124, '<f', spread)
        self.write(wh+0x12C, '<f', at_max)
        stack = 0x30010000
        self.write(stack, '<Iii', 0x10000000, armor, distance)
        emulator = self.emulator
        emulator.reg_write(UC_X86_REG_ESP, stack)
        emulator.reg_write(UC_X86_REG_ECX, damage & 0xFFFFFFFF)
        emulator.reg_write(UC_X86_REG_EDX, wh)
        self.trace = []
        emulator.emu_start(0x489180, 0x10000000, timeout=1000000, count=10000)
        if not self.trace or self.trace[-1] not in ('0x489260', '0x48926a', '0x4891c3'):
            raise RuntimeError('damage routine did not reach a verified return')
        value = emulator.reg_read(UC_X86_REG_EAX)
        return value if value < 2**31 else value-2**32


def main():
    probe = DamageProbe(ROOT/'gamemd.exe')
    cases = []
    for damage in (0, 1, 10, 75, 100, 125, 1000, 1500, 10000, -100):
        for armor in (0, 2, 6, 11, 19, 26):
            for verse in (0, .1, .2, .3, .7, 1, 2):
                values = [1.0]*28
                values[armor] = verse
                result = probe.run(damage, armor, verses=values)
                cases.append(dict(damage=damage, armor=armor, verse=verse,
                                  result=result, trace=list(probe.trace)))
                assert result == total_damage(damage, verse), cases[-1]
    rng = Random(4819180)
    for _ in range(400):
        damage = rng.randrange(-100, 20001)
        armor = rng.randrange(28)
        verse = rng.choice((0, .01, .2, .75, 1, 1.5, 2, -1))
        distance = rng.randrange(0, 2049)
        spread = rng.choice((0, .5, 1, 2.25, 5))
        at_max = rng.choice((0, .1, .5, .7, 1))
        values = [1.0]*28
        values[armor] = verse
        result = probe.run(damage, armor, distance, values, spread, at_max)
        expected = total_damage(damage, verse, distance, spread, at_max)
        case = dict(damage=damage, armor=armor, verse=verse, distance=distance,
                    spread=spread, at_max=at_max, result=result, expected=expected)
        assert result == expected, case
        cases.append(case)
    output = ROOT/'zizouqi/evidence/engine/damage-probe.json'
    output.write_text(json.dumps(dict(sha256=hashlib.sha256(probe.raw).hexdigest(),
        method='unicorn-x86-current-exe-synthetic-memory',
        fpu_control_word='0xE7F', cases=cases), indent=2), encoding='utf-8')
    print(f'{len(cases)} current-EXE damage calls completed: {output}')


if __name__ == '__main__':
    main()
