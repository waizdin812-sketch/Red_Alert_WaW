"""Check flat empty terrain contact and its pre-detonation height clamp."""
import hashlib
import json
from random import Random
import struct

import pefile
from capstone import Cs, CS_ARCH_X86, CS_MODE_32
from unicorn import UC_HOOK_CODE
from unicorn.x86_const import UC_X86_REG_EBX, UC_X86_REG_ESP

from .damage_probe import DamageProbe
from zizouqi.assets import ROOT
from zizouqi.ballistics import plane_ground_contact


def main():
    probe = DamageProbe(ROOT/'gamemd.exe')
    emulator, stack = probe.emulator, 0x30010000
    stopped = []
    def observe(uc, address, size, user_data):
        if address == 0x467666:
            stopped.append(address)
            uc.emu_stop()
    emulator.hook_add(UC_HOOK_CODE, observe)
    samples = [(ground, ground+offset) for ground in (-100, 0, 100)
               for offset in (-101., -100., -99.9, -1., -.1, 0., .1, 1.)]
    rng = Random(4675)
    samples += [(rng.randrange(-512, 513), rng.uniform(-1024, 1024)) for _ in range(500)]
    cases = []
    for ground, height in samples:
        probe.write(stack+0x10, '<i', ground)
        probe.write(stack+0x16, '<BB', 0, 0)
        probe.write(stack+0x64, '<I', 0)
        probe.write(stack+0x78, '<d', height)
        emulator.reg_write(UC_X86_REG_EBX, 0)
        emulator.reg_write(UC_X86_REG_ESP, stack)
        stopped.clear()
        probe.trace = []
        emulator.emu_start(0x4675DA, 0x4677A8, count=10000)
        actual_hit = bool(stopped)
        actual_height = struct.unpack('<d', emulator.mem_read(stack+0x78, 8))[0]
        expected_hit, expected_height = plane_ground_contact(height, ground)
        case = dict(height=height, ground_height=ground, actual_hit=actual_hit,
                    actual_height=actual_height, expected_hit=expected_hit, expected_height=expected_height)
        assert (actual_hit, actual_height) == (expected_hit, expected_height), case
        cases.append(case)
    pe = pefile.PE(data=probe.raw)
    decoder = Cs(CS_ARCH_X86, CS_MODE_32)
    instructions = [dict(address=hex(i.address), bytes=i.bytes.hex(), instruction=i.mnemonic+' '+i.op_str)
                    for i in decoder.disasm(pe.get_data(0x4675DA-0x400000, 0x8C), 0x4675DA)]
    output = ROOT/'zizouqi/evidence/engine/ground-contact-probe.json'
    output.write_text(json.dumps(dict(sha256=hashlib.sha256(probe.raw).hexdigest(),
        scope='Ground contact and height clamp with no bridges, collided objects or owner; '
              'terrain height supplied, excludes reflection and later detonation gates',
        instructions=instructions, cases=cases), indent=2)+'\n', encoding='utf-8')
    print(f'{len(cases)} current-EXE plane ground contact cases matched')


if __name__ == '__main__':
    main()
