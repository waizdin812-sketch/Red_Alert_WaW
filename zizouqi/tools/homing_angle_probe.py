"""Compare pitch angle stepping with the complete original helper."""
import hashlib
import itertools
import json
import struct

from unicorn.x86_const import UC_X86_REG_EAX, UC_X86_REG_ECX, UC_X86_REG_ESP

from .damage_probe import DamageProbe
from zizouqi.assets import ROOT
from zizouqi.homing import homing_angle_step


def main():
    probe = DamageProbe(ROOT/'gamemd.exe')
    uc = probe.emulator
    stack, current_ptr, desired_ptr, turn_ptr = 0x30010000, 0x20005000, 0x20006000, 0x20007000
    angles = (0, 1, 255, 16383, 16384, 32767, 32768, 49152, 65535)
    cases = []
    for current, desired, turn in itertools.product(angles, repeat=3):
        probe.write(current_ptr, '<H', current)
        probe.write(desired_ptr, '<H', desired)
        probe.write(turn_ptr, '<H', turn)
        probe.write(stack, '<III', 0x10000000, desired_ptr, turn_ptr)
        uc.reg_write(UC_X86_REG_ESP, stack)
        uc.reg_write(UC_X86_REG_ECX, current_ptr)
        probe.trace = []
        uc.emu_start(0x5B29C0, 0x10000000, count=1000)
        actual = (struct.unpack('<H', uc.mem_read(current_ptr, 2))[0],
                  bool(uc.reg_read(UC_X86_REG_EAX) & 255))
        expected = homing_angle_step(current, desired, turn)
        case = dict(current=current, desired=desired, turn=turn, actual=actual, expected=expected)
        assert actual == expected, case
        assert uc.reg_read(UC_X86_REG_ESP) == stack+12
        cases.append(case)
    (ROOT/'zizouqi/evidence/engine/homing-angle-probe.json').write_text(json.dumps(dict(
        sha256=hashlib.sha256(probe.raw).hexdigest(),
        scope='Complete 0x5B29C0 pitch angle step helper; excludes guidance strategy',
        cases=cases), indent=2)+'\n', encoding='utf-8')
    print(f'{len(cases)} current-EXE homing angle step cases matched')


if __name__ == '__main__':
    main()
