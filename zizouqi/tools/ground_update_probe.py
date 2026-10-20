"""Execute original flat ground clamp, matrix processing and position writeback."""
import hashlib
import itertools
import json
import struct

import pefile
from capstone import Cs, CS_ARCH_X86, CS_MODE_32
from unicorn import UC_HOOK_CODE
from unicorn.x86_const import UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EIP, UC_X86_REG_ESP

from .damage_probe import DamageProbe
from zizouqi.assets import ROOT
from zizouqi.ballistics import plane_ground_update


def main():
    probe = DamageProbe(ROOT/'gamemd.exe')
    uc, stack = probe.emulator, 0x30010000
    # Execute the actual flat matrix initializer selected at 0x75545F.
    probe.write(stack, '<I', 0x10000000)
    uc.reg_write(UC_X86_REG_ESP, stack)
    uc.reg_write(UC_X86_REG_ECX, 0xB45188)
    uc.emu_start(0x5AE860, 0x10000000, count=1000)
    matrix = struct.unpack('<12f', uc.mem_read(0xB45188, 48))
    assert matrix == (1., 0., 0., 0., 0., 1., 0., 0., 0., 0., 1., 0.)
    map_calls = []

    def observe(uc, address, size, user_data):
        if address == 0x6D6AD0:
            # Explicit flat-cell index query fixture, not original map traversal.
            call_stack = uc.reg_read(UC_X86_REG_ESP)
            return_address = struct.unpack('<I', uc.mem_read(call_stack, 4))[0]
            uc.reg_write(UC_X86_REG_EAX, 0)
            uc.reg_write(UC_X86_REG_ESP, call_stack+8)
            uc.reg_write(UC_X86_REG_EIP, return_address)
            map_calls.append(address)

    uc.hook_add(UC_HOOK_CODE, observe)
    cases = []
    for height, velocity, elasticity, owner in itertools.product(
            (-101., -100., -99.9, -.1, 0., .1, 100.),
            ((102.125, -33.7, -24.9), (.123456789, -.23456789, -88.99999999),
             (0., 0., 0.), (-1000.00001, 999.99999, 7.0000001),
             (70.123456789, -20.2, -35.9)),
            (-1., 0., .333333333333, .75, 1., 1.5), (False, True)):
        probe.write(stack+0x10, '<i', 0)
        probe.write(stack+0x16, '<BB', 0, 0)
        probe.write(stack+0x18, '<B', 0)
        probe.write(stack+0x20, '<i', 0)
        probe.write(stack+0x44, '<iii', 100, 200, int(height))
        probe.write(stack+0x50, '<d', elasticity)
        probe.write(stack+0x64, '<I', 0x20007000 if owner else 0)
        probe.write(stack+0x68, '<ddd', 100.75, 200.5, height)
        probe.write(stack+0x90, '<ddd', *velocity)
        uc.reg_write(UC_X86_REG_ESP, stack)
        uc.reg_write(UC_X86_REG_EBX, 0)
        map_calls.clear()
        probe.trace = []
        uc.emu_start(0x4675DA, 0x4677D3, count=10000)
        contact = bool(uc.mem_read(stack+0x18, 1)[0])
        actual_height = struct.unpack('<d', uc.mem_read(stack+0x78, 8))[0]
        actual_velocity = struct.unpack('<ddd', uc.mem_read(stack+0x90, 24))
        written = struct.unpack('<iii', uc.mem_read(stack+0x24, 12))
        expected = plane_ground_update(height, velocity, elasticity=elasticity, has_owner=owner)
        case = dict(height=height, velocity=velocity, elasticity=elasticity, has_owner=owner,
                    actual=(contact, actual_height, actual_velocity), expected=expected,
                    position_writeback=written, flat_cell_queries=len(map_calls))
        assert case['actual'] == expected, case
        assert written == (100, 200, int(expected[1])), case
        assert len(map_calls) == int(contact), case
        cases.append(case)
    pe, decoder = pefile.PE(data=probe.raw), Cs(CS_ARCH_X86, CS_MODE_32)
    instructions = {}
    for label, address, length in (
            ('flat_initializer_selection', 0x75545F, 10),
            ('identity_initializer', 0x5AE860, 0x2B),
            ('ground_update_and_writeback', 0x4675DA, 0x1F9),
            ('elasticity_default', 0x46BC65, 0x3F),
            ('elasticity_ini_read', 0x46BF5B, 0x34),
            ('elasticity_loading_into_stack', 0x467402, 0x30)):
        instructions[label] = [dict(address=hex(i.address), bytes=i.bytes.hex(),
                                    instruction=i.mnemonic+' '+i.op_str)
                               for i in decoder.disasm(pe.get_data(address-0x400000, length), address)]
    (ROOT/'zizouqi/evidence/engine/ground-update-probe.json').write_text(json.dumps(dict(
        sha256=hashlib.sha256(probe.raw).hexdigest(),
        scope='Original ground clamp, flat matrix arithmetic and position writeback; '
              'map slope query injected as index zero; no bridge or object flags; '
              'does not execute full Bullet AI or detonation',
        fpu_control_word='0xE7F', flat_matrix=matrix, instructions=instructions, cases=cases),
        indent=2)+'\n', encoding='utf-8')
    print(f'{len(cases)} current-EXE flat ground update/writeback cases matched')


if __name__ == '__main__':
    main()
