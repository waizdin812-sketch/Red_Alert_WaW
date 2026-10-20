"""Execute connected yaw/target-pitch/rebuild blocks with aircraft target flag."""
import hashlib
import itertools
import json
import struct

from unicorn.x86_const import UC_X86_REG_EBP, UC_X86_REG_EDI, UC_X86_REG_ESI, UC_X86_REG_ESP

from .damage_probe import DamageProbe
from zizouqi.assets import ROOT
from zizouqi.homing import homing_direct_guidance


def main():
    probe = DamageProbe(ROOT/'gamemd.exe')
    uc = probe.emulator
    stack, velocity_ptr, frame, turn_ptr = 0x30010000, 0x20005000, 0x20006000, 0x20007000
    vectors = ((1., 0., 0.), (0., 1., 0.), (-1., 0., 0.), (0., -1., 0.),
               (20.5, -12.7, 50.), (-.125, .875, -100.), (0., 0., 0.))
    cases = []
    for velocity, delta, turn, level in itertools.product(
            vectors, vectors, (0, 1, 256, 2048, 8192, 32767, 32768, 65535), (False, True)):
        probe.write(velocity_ptr, '<ddd', *velocity)
        probe.write(stack+0x34, '<I', velocity_ptr)
        probe.write(stack+0x80, '<ddd', *delta)
        probe.write(frame+0xC, '<I', turn_ptr)
        probe.write(frame+0x10, '<IIII', 1, 0, 0, int(level))
        probe.write(turn_ptr, '<I', turn)
        uc.reg_write(UC_X86_REG_ESP, stack)
        uc.reg_write(UC_X86_REG_EBP, frame)
        uc.reg_write(UC_X86_REG_ESI, velocity_ptr)
        uc.reg_write(UC_X86_REG_EDI, turn_ptr)
        probe.trace = []
        uc.emu_start(0x5B2493, 0x5B28F1, count=30000)
        actual = struct.unpack('<ddd', uc.mem_read(velocity_ptr, 24))
        expected = homing_direct_guidance(velocity, delta, turn, level)
        case = dict(velocity=velocity, delta=delta, turn=turn, level=level,
                    actual=actual, expected=expected)
        assert actual == expected, case
        assert uc.reg_read(UC_X86_REG_ESP) == stack
        cases.append(case)
    (ROOT/'zizouqi/evidence/engine/homing-direct-probe.json').write_text(json.dumps(dict(
        sha256=hashlib.sha256(probe.raw).hexdigest(), fpu_control_word='0xE7F',
        scope='Continuous 0x5B2493..0x5B28F1 with aircraft target flag; '
              'excludes movement, terrain branch, return-distance and collision',
        cases=cases), indent=2)+'\n', encoding='utf-8')
    print(f'{len(cases)} current-EXE connected homing direct guidance cases matched')


if __name__ == '__main__':
    main()
