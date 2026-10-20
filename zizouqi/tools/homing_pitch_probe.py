"""Execute the complete original homing pitch velocity reconstruction helper."""
import hashlib
import itertools
import json
import struct
from random import Random

import pefile
from capstone import Cs, CS_ARCH_X86, CS_MODE_32
from unicorn.x86_const import UC_X86_REG_ECX, UC_X86_REG_ESP

from .damage_probe import DamageProbe
from zizouqi.assets import ROOT
from zizouqi.homing import homing_pitch_velocity


def main():
    probe = DamageProbe(ROOT/'gamemd.exe')
    uc = probe.emulator
    stack, velocity_ptr, pitch_ptr = 0x30010000, 0x20005000, 0x20006000
    vectors = ((1., 0., 0.), (0., 1., 0.), (-1., 0., 0.), (0., -1., 0.),
               (20.5, -12.7, 50.), (-.125, .875, -100.), (0., 0., 0.),
               (0., 0., 40.), (0., 0., -40.), (40., 0., .0001),
               (1., 1., 1.), (37.2, -19.3, -1.5))
    pitches = (0, 1, 8192, 16382, 16383, 16384, 16385, 24576, 32767, 32768, 49152, 65535)
    cases = []
    inputs = list(itertools.product(vectors, pitches))
    rng = Random(0x5B2A30)
    inputs.extend((tuple(rng.uniform(-100, 100) for _ in range(3)), rng.randrange(65536))
                  for _ in range(500))
    for velocity, pitch in inputs:
        probe.write(velocity_ptr, '<ddd', *velocity)
        probe.write(pitch_ptr, '<H', pitch)
        probe.write(stack, '<II', 0x10000000, pitch_ptr)
        uc.reg_write(UC_X86_REG_ESP, stack)
        uc.reg_write(UC_X86_REG_ECX, velocity_ptr)
        probe.trace = []
        uc.emu_start(0x5B2A30, 0x10000000, count=10000)
        actual = struct.unpack('<ddd', uc.mem_read(velocity_ptr, 24))
        expected = homing_pitch_velocity(velocity, pitch)
        case = dict(velocity=velocity, pitch=pitch, actual=actual, expected=expected)
        assert actual == expected, case
        assert uc.reg_read(UC_X86_REG_ESP) == stack+8
        cases.append(case)
    pe, decoder = pefile.PE(data=probe.raw), Cs(CS_ARCH_X86, CS_MODE_32)
    instructions = [dict(address=hex(i.address), bytes=i.bytes.hex(),
                         instruction=i.mnemonic+' '+i.op_str)
                    for i in decoder.disasm(pe.get_data(0x5B2A30-0x400000, 0x156), 0x5B2A30)]
    (ROOT/'zizouqi/evidence/engine/homing-pitch-probe.json').write_text(json.dumps(dict(
        sha256=hashlib.sha256(probe.raw).hexdigest(), fpu_control_word='0xE7F',
        scope='Complete 0x5B2A30 velocity reconstruction; excludes pitch selection and map queries',
        instructions=instructions, cases=cases), indent=2)+'\n', encoding='utf-8')
    print(f'{len(cases)} current-EXE homing pitch velocity cases matched')


if __name__ == '__main__':
    main()
