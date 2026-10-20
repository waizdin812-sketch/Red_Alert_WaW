"""Verify actual atan table, FireAt heading and horizontal vector rotation."""
import hashlib
import json
import struct

import pefile
from capstone import Cs, CS_ARCH_X86, CS_MODE_32
from unicorn.x86_const import UC_X86_REG_EAX, UC_X86_REG_ESP

from .damage_probe import DamageProbe
from zizouqi.assets import ROOT
from zizouqi.ballistics import _atan_table, engine_atan2, firing_heading, horizontal_velocity


def main():
    probe = DamageProbe(ROOT/'gamemd.exe')
    pe = pefile.PE(data=probe.raw)
    table_bytes = pe.get_data(0x8610B4-0x400000, 4097*4)
    assert struct.unpack('<4097f', table_bytes) == _atan_table()
    emulator, stack = probe.emulator, 0x30010000
    # Store the function's x87 return into an explicit fixture output.
    emulator.mem_write(0x10000100, b'\xdd\x1d'+struct.pack('<I', 0x2000E000))
    angles, headings, velocities = [], [], []
    for dx in (-1024, -256, -1, 0, 1, 256, 1024):
        for dy in (-1024, -256, -1, 0, 1, 256, 1024):
            probe.write(stack, '<Idd', 0x10000100, -dy, dx)
            emulator.reg_write(UC_X86_REG_ESP, stack)
            emulator.emu_start(0x4CAE30, 0x10000106, count=10000)
            angle = struct.unpack('<d', emulator.mem_read(0x2000E000, 8))[0]
            expected_angle = engine_atan2(-dy, dx)
            assert angle == expected_angle, (dx, dy, angle, expected_angle)
            angles.append(dict(dx=dx, dy=dy, actual=angle, expected=expected_angle))
            probe.write(stack+0x94, '<i', dx)
            emulator.reg_write(UC_X86_REG_EAX, dy & 0xFFFFFFFF)
            emulator.reg_write(UC_X86_REG_ESP, stack)
            emulator.emu_start(0x6FE902, 0x6FE98A, count=10000)
            heading = struct.unpack('<H', emulator.mem_read(stack+0x18, 2))[0]
            expected_heading = firing_heading(dx, dy)
            assert heading == expected_heading, (dx, dy, heading, expected_heading)
            headings.append(dict(dx=dx, dy=dy, actual=heading, expected=expected_heading))
            for scale in (0., 1., 41.99999999999999, 102.):
                probe.write(stack+0x18, '<H', heading)
                probe.write(stack+0x50, '<ddd', scale, 0., 0.)
                emulator.reg_write(UC_X86_REG_ESP, stack)
                emulator.emu_start(0x6FEBEB, 0x6FEC8F, count=10000)
                actual = struct.unpack('<ddd', emulator.mem_read(stack+0x50, 24))
                expected = horizontal_velocity(scale, heading)
                assert actual == expected, (scale, heading, actual, expected)
                velocities.append(dict(scale=scale, heading=heading, actual=actual, expected=expected))
    decoder = Cs(CS_ARCH_X86, CS_MODE_32)
    instructions = {}
    for name, address, length in (('atan2', 0x4CAE30, 0xB2),
                                  ('heading', 0x6FE902, 0x45), ('horizontal_rotation', 0x6FEBEB, 0xA4)):
        instructions[name] = [dict(address=hex(i.address), bytes=i.bytes.hex(), instruction=i.mnemonic+' '+i.op_str)
                             for i in decoder.disasm(pe.get_data(address-0x400000, length), address)]
    output = ROOT/'zizouqi/evidence/engine/heading-velocity-probe.json'
    output.write_text(json.dumps(dict(sha256=hashlib.sha256(probe.raw).hexdigest(),
        scope='Atan2, heading and horizontal vector blocks for nonsteering/nondropping shots; '
              'excludes FLH, radial fire, initial heading caller gates and pitch',
        fpu_control_word='0xE7F', atan_table=dict(address='0x8610B4', entries=4097,
            sha256=hashlib.sha256(table_bytes).hexdigest()), instructions=instructions,
        angles=angles, headings=headings, velocities=velocities), indent=2)+'\n', encoding='utf-8')
    print(f'{len(angles)} atan2, {len(headings)} headings, {len(velocities)} horizontal velocities '
          'and 4097 atan entries matched current EXE')


if __name__ == '__main__':
    main()
