"""Execute the complete original high-arc selector with virtual query fixtures."""
import hashlib
import itertools
import json
import struct

import pefile
from capstone import Cs, CS_ARCH_X86, CS_MODE_32
from unicorn.x86_const import UC_X86_REG_EAX, UC_X86_REG_ECX, UC_X86_REG_ESP

from .damage_probe import DamageProbe
from zizouqi.assets import ROOT
from zizouqi.ballistics import select_lobber


def main():
    probe = DamageProbe(ROOT/'gamemd.exe')
    uc, stack = probe.emulator, 0x30010000
    firer, target, vtable, weapon, slot, coords = (
        0x20005000, 0x20006000, 0x20007000, 0x20008000, 0x20009000, 0x2000A000)
    probe.write(firer, '<I', vtable)
    probe.write(target, '<I', vtable)
    probe.write(vtable+0x3F8, '<I', 0x10000100)
    probe.write(vtable+0x48, '<I', 0x10000110)
    uc.mem_write(0x10000100, b'\xb8'+struct.pack('<I', slot)+b'\xc2\x04\x00')
    uc.mem_write(0x10000110, b'\xb8'+struct.pack('<I', coords)+b'\xc2\x04\x00')
    cases = []
    for configured, has_weapon, source, dest in itertools.product(
            (False, True), (False, True), ((0, 0, 0), (100, -200, 50)),
            (None, (0, 0, 0), (0, 0, 1), (128, 0, 128), (128, 0, 129),
             (129, 0, 129), (129, 0, 128), (201, 0, 201),
             (-512, 256, 600), (100, -200, -100))):
        probe.write(slot, '<I', weapon if has_weapon else 0)
        probe.write(weapon+0x12E, '<B', configured)
        probe.write(firer+0x9C, '<iii', *source)
        probe.write(firer+0x2B4, '<I', target if dest is not None else 0)
        probe.write(coords, '<iii', *(dest or (0, 0, 0)))
        probe.write(stack, '<Ii', 0x10000000, 0)
        uc.reg_write(UC_X86_REG_ESP, stack)
        uc.reg_write(UC_X86_REG_ECX, firer)
        probe.trace = []
        uc.emu_start(0x70D590, 0x10000000, count=10000)
        actual = bool(uc.reg_read(UC_X86_REG_EAX) & 255)
        expected = select_lobber(configured, source, dest, has_weapon)
        case = dict(configured=configured, has_weapon=has_weapon, source=source,
                    target=dest, actual=actual, expected=expected)
        assert actual == expected, case
        assert uc.reg_read(UC_X86_REG_ESP) == stack+8
        cases.append(case)
    pe, decoder = pefile.PE(data=probe.raw), Cs(CS_ARCH_X86, CS_MODE_32)
    instructions = [dict(address=hex(i.address), bytes=i.bytes.hex(),
                          instruction=i.mnemonic+' '+i.op_str)
                    for i in decoder.disasm(pe.get_data(0x70D590-0x400000, 0xE0), 0x70D590)]
    assert pe.get_data(0x849360-0x400000, 7) == b'Lobber\0'
    ini_instructions = [dict(address=hex(i.address), bytes=i.bytes.hex(),
                              instruction=i.mnemonic+' '+i.op_str)
                        for i in decoder.disasm(pe.get_data(0x77273C-0x400000, 0x32), 0x77273C)]
    (ROOT/'zizouqi/evidence/engine/lobber-probe.json').write_text(json.dumps(dict(
        sha256=hashlib.sha256(probe.raw).hexdigest(),
        scope='Complete 0x70D590 with synthetic weapon-slot and target-coordinate virtual methods; '
              'no original map/target lookup or full FireAt',
        instructions=instructions, ini_read_instructions=ini_instructions,
        ini_string_address='0x849360', cases=cases), indent=2)+'\n', encoding='utf-8')
    print(f'{len(cases)} current-EXE complete Lobber selector cases matched')


if __name__ == '__main__':
    main()
