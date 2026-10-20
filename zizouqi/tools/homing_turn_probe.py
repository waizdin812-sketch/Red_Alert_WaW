"""Verify original per-object ROT variation and near-target multiplier."""
import hashlib
import itertools
import json
import struct

import pefile
from capstone import Cs, CS_ARCH_X86, CS_MODE_32
from unicorn.x86_const import UC_X86_REG_EAX, UC_X86_REG_EBP, UC_X86_REG_EDI, UC_X86_REG_ESI, UC_X86_REG_ESP

from .damage_probe import DamageProbe
from zizouqi.assets import ROOT
from zizouqi.homing import homing_turn_rate


def main():
    probe = DamageProbe(ROOT/'gamemd.exe')
    uc, stack, bullet, projectile, vtable, coords = (
        probe.emulator, 0x30010000, 0x20005000, 0x20006000, 0x20007000, 0x20008000)
    probe.write(bullet, '<I', vtable)
    probe.write(bullet+0xAC, '<I', projectile)
    probe.write(vtable+0x48, '<I', 0x10000100)
    uc.mem_write(0x10000100, b'\xb8'+struct.pack('<I', coords)+b'\xc2\x04\x00')
    cases = []
    source = (1280, 1536, 100)
    probe.write(coords, '<iii', *source)
    for frame, object_id, rot, variation, target in itertools.product(
            (-1, 0, 1, 14, 15, 0x7FFFFFFF), (0, 1, 14, 1000),
            (-1, 0, 1, 40, 256), (0., .1, .3, 1.),
            ((1408, 1536, 100), (1536, 1536, 100), (1537, 1536, 100),
             (1280, 1536, 500))):
        probe.write(stack+0x30, '<iii', *target)
        probe.write(0xA8ED84, '<i', frame)
        probe.write(0x20001000+0x598, '<d', variation)
        probe.write(projectile+0x2DC, '<i', rot)
        uc.reg_write(UC_X86_REG_ESP, stack)
        uc.reg_write(UC_X86_REG_EBP, bullet)
        uc.reg_write(UC_X86_REG_EAX, object_id)
        uc.reg_write(UC_X86_REG_ESI, 0x20001000+0x598)
        probe.trace = []
        uc.emu_start(0x466BC5, 0x466CB4, count=10000)
        actual = uc.reg_read(UC_X86_REG_EDI)
        actual = actual if actual < 0x80000000 else actual-0x100000000
        expected = homing_turn_rate(rot, variation, frame, object_id, source, target)
        case = dict(frame=frame, object_id=object_id, rot=rot, variation=variation,
                    source=source, target=target, actual=actual, expected=expected)
        assert actual == expected, case
        cases.append(case)
    pe, decoder = pefile.PE(data=probe.raw), Cs(CS_ARCH_X86, CS_MODE_32)
    instructions = [dict(address=hex(i.address), bytes=i.bytes.hex(),
                          instruction=i.mnemonic+' '+i.op_str)
                    for i in decoder.disasm(pe.get_data(0x466BC5-0x400000, 0xEF), 0x466BC5)]
    (ROOT/'zizouqi/evidence/engine/homing-turn-probe.json').write_text(json.dumps(dict(
        sha256=hashlib.sha256(probe.raw).hexdigest(), fpu_control_word='0xE7F',
        scope='Original ROT variation and near-target gain; object ID and source-coordinate '
              'virtual result injected; excludes guidance vector update and collision',
        instructions=instructions, cases=cases), indent=2)+'\n', encoding='utf-8')
    print(f'{len(cases)} current-EXE homing turn-rate cases matched')


if __name__ == '__main__':
    main()
