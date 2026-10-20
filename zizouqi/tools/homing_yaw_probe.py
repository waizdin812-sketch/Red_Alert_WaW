"""Execute original guidance yaw quantization, tolerance and direction block."""
import hashlib
import itertools
import json
import struct

import pefile
from capstone import Cs, CS_ARCH_X86, CS_MODE_32
from unicorn.x86_const import UC_X86_REG_EBP, UC_X86_REG_ESI, UC_X86_REG_ESP

from .damage_probe import DamageProbe
from zizouqi.assets import ROOT
from zizouqi.homing import homing_horizontal_heading, homing_horizontal_velocity


def main():
    probe = DamageProbe(ROOT/'gamemd.exe')
    uc, stack, velocity_ptr, frame, turn_ptr = (
        probe.emulator, 0x30010000, 0x20005000, 0x20006000, 0x20007000)
    vectors = ((1., 0., 0.), (0., 1., 0.), (-1., 0., 0.), (0., -1., 0.),
               (20.5, -12.7, 50.), (-.125, .875, -100.), (0., 0., 0.))
    cases = []
    for velocity, delta, turn in itertools.product(vectors, vectors, (0, 1, 256, 2048, 8192, 32767, 32768, 65535)):
        probe.write(velocity_ptr, '<ddd', *velocity)
        probe.write(stack+0x34, '<I', velocity_ptr)
        probe.write(stack+0x80, '<ddd', *delta)
        probe.write(frame+0xC, '<I', turn_ptr)
        probe.write(turn_ptr, '<I', turn)
        uc.reg_write(UC_X86_REG_ESP, stack)
        uc.reg_write(UC_X86_REG_EBP, frame)
        uc.reg_write(UC_X86_REG_ESI, velocity_ptr)
        probe.trace = []
        uc.emu_start(0x5B2493, 0x5B25C0, count=10000)
        actual = struct.unpack('<H', uc.mem_read(stack+0x14, 2))[0]
        expected = homing_horizontal_heading(velocity, delta, turn)
        case = dict(velocity=velocity, delta=delta, turn=turn, actual=actual, expected=expected)
        assert actual == expected, case
        assert uc.reg_read(UC_X86_REG_ESP) == stack
        rebuilt = struct.unpack('<ddd', uc.mem_read(velocity_ptr, 24))
        expected_velocity = homing_horizontal_velocity(velocity, expected)
        case.update(actual_velocity=rebuilt, expected_velocity=expected_velocity)
        assert rebuilt == expected_velocity, case
        assert uc.reg_read(UC_X86_REG_ESP) == stack
        cases.append(case)
    pe, decoder = pefile.PE(data=probe.raw), Cs(CS_ARCH_X86, CS_MODE_32)
    instructions = [dict(address=hex(i.address), bytes=i.bytes.hex(),
                          instruction=i.mnemonic+' '+i.op_str)
                    for i in decoder.disasm(pe.get_data(0x5B2493-0x400000, 0x12D), 0x5B2493)]
    (ROOT/'zizouqi/evidence/engine/homing-yaw-probe.json').write_text(json.dumps(dict(
        sha256=hashlib.sha256(probe.raw).hexdigest(), fpu_control_word='0xE7F',
        scope='Original guidance yaw and XY velocity reconstruction with actual atan2 and angular helpers; '
              'velocity, target delta and raw turn step supplied; excludes pitch and map queries',
        instructions=instructions, cases=cases), indent=2)+'\n', encoding='utf-8')
    print(f'{len(cases)} current-EXE homing horizontal heading and velocity cases matched')


if __name__ == '__main__':
    main()
