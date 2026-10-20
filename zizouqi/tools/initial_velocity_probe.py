"""Verify FireAt initial speed limiting and horizontal velocity scale block."""
import hashlib
import json
import struct

import pefile
from capstone import Cs, CS_ARCH_X86, CS_MODE_32
from unicorn.x86_const import UC_X86_REG_EBX, UC_X86_REG_ESI, UC_X86_REG_ESP

from .damage_probe import DamageProbe
from zizouqi.assets import ROOT
from zizouqi.ballistics import initial_velocity_scale


def main():
    probe = DamageProbe(ROOT/'gamemd.exe')
    emulator, stack = probe.emulator, 0x30010000
    weapon, projectile, firer, vtable, techno_type, bullet = (
        0x20005000, 0x20006000, 0x20007000, 0x20008000, 0x20009000, 0x2000A000)
    probe.write(weapon+0xA0, '<I', projectile)
    probe.write(firer, '<I', vtable)
    probe.write(vtable+0x84, '<I', 0x10000100)
    emulator.mem_write(0x10000100, b'\xb8'+struct.pack('<I', techno_type)+b'\xc3')
    cases = []
    for speed in (0, 1, 40, 102, 200):
        for delta in ((1, 0, 0), (64, 0, 0), (128, 0, 0), (512, 0, 0),
                      (768, 1024, 100), (-1024, -512, -200)):
            for rot in (-1, 0, 40):
                for vertical in (False, True):
                    for radial_segments in (0, 8):
                        probe.write(stack+0x94, '<iii', *delta)
                        probe.write(stack+0x28, '<i', speed)
                        probe.write(stack+0x3C, '<I', bullet)
                        probe.write(projectile+0x2DC, '<i', rot)
                        probe.write(projectile+0x2C0, '<B', vertical)
                        probe.write(techno_type+0x6A4, '<i', radial_segments)
                        probe.write(weapon+0xA8, '<i', 123)
                        probe.write(bullet+0x110, '<i', -999)
                        emulator.reg_write(UC_X86_REG_EBX, weapon)
                        emulator.reg_write(UC_X86_REG_ESI, firer)
                        emulator.reg_write(UC_X86_REG_ESP, stack)
                        probe.trace = []
                        emulator.emu_start(0x6FE98A, 0x6FEABF, count=10000)
                        actual = struct.unpack('<ddd', emulator.mem_read(stack+0x50, 24))
                        expected = (initial_velocity_scale(speed, delta, rot, vertical, radial_segments), 0., 0.)
                        actual_stored_speed = struct.unpack('<i', emulator.mem_read(bullet+0x110, 4))[0]
                        expected_stored_speed = 123 if rot > 0 or vertical else -999
                        case = dict(speed=speed, delta=delta, rot=rot, vertical=vertical,
                            radial_segments=radial_segments, actual=actual, expected=expected,
                            actual_stored_speed=actual_stored_speed, expected_stored_speed=expected_stored_speed)
                        assert actual == expected and actual_stored_speed == expected_stored_speed, case
                        cases.append(case)
    pe = pefile.PE(data=probe.raw)
    decoder = Cs(CS_ARCH_X86, CS_MODE_32)
    instructions = [dict(address=hex(i.address), bytes=i.bytes.hex(), instruction=i.mnemonic+' '+i.op_str)
                    for i in decoder.disasm(pe.get_data(0x6FE98A-0x400000, 0x135), 0x6FE98A)]
    output = ROOT/'zizouqi/evidence/engine/initial-velocity-probe.json'
    output.write_text(json.dumps(dict(sha256=hashlib.sha256(probe.raw).hexdigest(),
        scope='Initial speed cap, homing/vertical override and unrotated vector; '
              'deltas and type query supplied; excludes heading/pitch and FLH',
        fpu_control_word='0xE7F', instructions=instructions, cases=cases), indent=2)+'\n', encoding='utf-8')
    print(f'{len(cases)} current-EXE initial velocity cases matched')


if __name__ == '__main__':
    main()
