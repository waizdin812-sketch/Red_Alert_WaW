"""Execute the first Bullet AI target-cell contact branch in current PE."""
import hashlib
import json
import struct

import pefile
from capstone import Cs, CS_ARCH_X86, CS_MODE_32
from unicorn import UC_HOOK_CODE
from unicorn.x86_const import UC_X86_REG_EBP, UC_X86_REG_ESP

from .damage_probe import DamageProbe
from zizouqi.assets import ROOT
from zizouqi.ballistics import target_cell_contact


def main():
    probe = DamageProbe(ROOT/'gamemd.exe')
    emulator = probe.emulator
    bullet, projectile, vtable, stack = 0x20005000, 0x20006000, 0x20007000, 0x30010000
    probe.write(bullet, '<I', vtable)
    probe.write(bullet+0xAC, '<I', projectile)
    probe.write(vtable+0x1C8, '<I', 0x10000100)
    emulator.mem_write(0x10000100, b'\xa1'+struct.pack('<I', 0x20008000)+b'\xc3')
    stopped = []
    def observe(uc, address, size, user_data):
        if address == 0x467B7A:
            stopped.append(address)
            uc.emu_stop()
    emulator.hook_add(UC_HOOK_CODE, observe)
    cases = []
    coordinates = (-257, -256, -255, -1, 0, 1, 255, 256, 257)
    for x in coordinates:
        for tx in coordinates:
            for y, ty in ((100, 100), (255, 256)):
                for level_height in (104, 208):
                    for height in (-1, 0, 2*level_height-1, 2*level_height):
                        for vertical in (False, True):
                            probe.write(stack+0x24, '<iii', x, y, height)
                            probe.write(stack+0x20, '<I', 0)
                            probe.write(stack+0x18, '<I', 0)
                            probe.write(bullet+0x140, '<iii', tx, ty, 0)
                            probe.write(projectile+0x2C0, '<B', vertical)
                            probe.write(0x89DE70, '<i', level_height)
                            # A synthetic virtual GetHeight callback; its return
                            # value is an explicit input, not emulated map logic.
                            probe.write(0x20008000, '<i', height)
                            emulator.reg_write(UC_X86_REG_EBP, bullet)
                            emulator.reg_write(UC_X86_REG_ESP, stack)
                            stopped.clear()
                            probe.trace = []
                            emulator.emu_start(0x4677D3, 0x467890, timeout=1000000, count=10000)
                            actual = bool(stopped)
                            expected = target_cell_contact((x, y), (tx, ty), height, level_height, vertical)
                            case = dict(position=[x, y], target=[tx, ty], height=height,
                                level_height=level_height, vertical=vertical, actual=actual, expected=expected)
                            assert actual == expected, case
                            if actual:
                                assert struct.unpack('<I', emulator.mem_read(stack+0x20, 4))[0] == 1
                                assert emulator.mem_read(stack+0x18, 1) == b'\x01'
                                assert emulator.mem_read(stack+0x1F, 1) == b'\x01'
                            cases.append(case)
    pe = pefile.PE(data=probe.raw)
    decoder = Cs(CS_ARCH_X86, CS_MODE_32)
    instructions = [dict(address=hex(i.address), bytes=i.bytes.hex(),
                         instruction=i.mnemonic+' '+i.op_str)
                    for i in decoder.disasm(pe.get_data(0x4677D3-0x400000, 0xBD), 0x4677D3)]
    output = ROOT/'zizouqi/evidence/engine/target-contact-probe.json'
    output.write_text(json.dumps(dict(sha256=hashlib.sha256(probe.raw).hexdigest(),
        scope='First target-cell detonation branch; virtual height is injected; '
              'excludes terrain, bridges, buildings, ground collision and other detonation paths',
        instructions=instructions, cases=cases), indent=2)+'\n', encoding='utf-8')
    print(f'{len(cases)} current-EXE target-cell contact cases matched')


if __name__ == '__main__':
    main()
