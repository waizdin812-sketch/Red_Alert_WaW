"""Execute original gattling rise/decay, including the current cyclic patch."""
import hashlib
import itertools
import json
import struct

from unicorn import UC_HOOK_CODE
from unicorn.x86_const import UC_X86_REG_EAX, UC_X86_REG_ECX, UC_X86_REG_EIP, UC_X86_REG_ESP

from .damage_probe import DamageProbe
from zizouqi.assets import ROOT
from zizouqi.weapons import gattling_update


def main():
    probe = DamageProbe(ROOT/'gamemd.exe')
    uc = probe.emulator
    obj, vtable, typ, ext, weapon, wrapper = (0x20008000, 0x20009000, 0x2000A000,
                                            0x2000C000, 0x2000D000, 0x2000E000)
    stack = 0x30010000
    probe.write(obj, '<I', vtable)
    probe.write(vtable+0x84, '<I', 0x2000F000)
    probe.write(vtable+0x3F8, '<I', 0x2000F010)
    uc.mem_write(0x2000F000, b'\xb8'+struct.pack('<I', typ)+b'\xc3')
    uc.mem_write(0x2000F010, b'\xb8'+struct.pack('<I', wrapper)+b'\xc2\x04\x00')
    probe.write(wrapper, '<I', weapon)
    probe.write(typ+0xA90, '<I', ext)
    probe.write(typ+0xCD8, '<iiii', 3, 5, 40, 400)
    probe.write(typ+0xCF4, '<iii', 5, 40, 400)
    probe.write(typ+0xD0C, '<ii', 1, 10)

    def fixture(emulator, address, size, data):
        if address in (0x405D40, 0x406060, 0x750010):
            # Audio backend and veterancy query are explicit external fixtures.
            sp = emulator.reg_read(UC_X86_REG_ESP)
            result = struct.unpack('<I', emulator.mem_read(sp, 4))[0]
            emulator.reg_write(UC_X86_REG_ESP, sp+4)
            emulator.reg_write(UC_X86_REG_EAX, 0)
            emulator.reg_write(UC_X86_REG_EIP, result)
    uc.hook_add(UC_HOOK_CODE, fixture)
    cases = []
    for value, stage, frames, cyclic, attacking in itertools.product(
            (0, 4, 5, 6, 39, 40, 41, 399, 400, 401), range(3), (0, 1, 5), (False, True), (False, True)):
        config = dict(stages=[5, 40, 400], rate_up=1, rate_down=10, cyclic=cyclic)
        probe.write(ext+0xEB, '<B', cyclic)
        probe.write(obj+0x140, '<ii', stage, value)
        probe.write(stack, '<Ii', 0x10000000, frames)
        uc.reg_write(UC_X86_REG_ESP, stack)
        uc.reg_write(UC_X86_REG_ECX, obj)
        probe.trace = []
        uc.emu_start(0x70DE70 if attacking else 0x70E000, 0x10000000, count=10000)
        actual_stage, actual_value = struct.unpack('<ii', uc.mem_read(obj+0x140, 8))
        expected = gattling_update(value, stage, config, attacking, frames)
        case = dict(value=value, stage=stage, frames=frames, cyclic=cyclic, attacking=attacking,
                    actual=[actual_value, actual_stage], expected=expected)
        assert (actual_value, actual_stage) == expected, case
        assert uc.reg_read(UC_X86_REG_ESP) == stack+8
        cases.append(case)
    (ROOT/'zizouqi/evidence/engine/gattling-probe.json').write_text(json.dumps(dict(
        sha256=hashlib.sha256(probe.raw).hexdigest(),
        scope='Original complete 0x70DE70 and 0x70E000 including 0xC31A00 cyclic patch; '
              'normal rank and synthetic type/weapon/audio callbacks; excludes caller firing eligibility',
        cases=cases), indent=2)+'\n', encoding='utf-8')
    print(f'{len(cases)} current-EXE gattling rise/decay cases matched')


if __name__ == '__main__':
    main()
