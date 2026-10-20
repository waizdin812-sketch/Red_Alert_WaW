"""Execute both original target-loss paths and actual Cell coordinate queries."""
import hashlib
import itertools
import json
import struct

from unicorn import UC_HOOK_CODE
from unicorn.x86_const import (UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ECX,
    UC_X86_REG_EDI, UC_X86_REG_EIP, UC_X86_REG_ESI, UC_X86_REG_ESP)

from .damage_probe import DamageProbe
from zizouqi.assets import ROOT
from zizouqi.homing import homing_lost_target_cell, homing_cell_coords


def main():
    probe = DamageProbe(ROOT/'gamemd.exe')
    uc, stack = probe.emulator, 0x30010000
    bullet, target, vtable, coords, cell, out = (
        0x20005000, 0x20006000, 0x20007000, 0x20008000, 0x20009000, 0x2000A000)
    probe.write(stack, '<I', 0x10000000)
    uc.reg_write(UC_X86_REG_ESP, stack)
    uc.emu_start(0x466270, 0x10000000, count=100)
    assert struct.unpack('<hh', uc.mem_read(0x89DDF0, 4)) == (0, 0)
    probe.write(target, '<I', vtable)
    probe.write(vtable+0x48, '<I', 0x10000100)
    probe.write(vtable+0x54, '<I', 0x10000120)
    uc.mem_write(0x10000100, b'\xb8'+struct.pack('<I', coords)+b'\xc2\x04\x00')
    uc.mem_write(0x10000120, b'\xa1'+struct.pack('<I', target+0x20)+b'\xc3')
    map_calls, terrain = [], 0

    def external(uc, address, size, data):
        if address not in (0x5657A0, 0x47B3A0):
            return
        sp = uc.reg_read(UC_X86_REG_ESP)
        if address == 0x5657A0:
            pointer = struct.unpack('<I', uc.mem_read(sp+4, 4))[0]
            pair = struct.unpack('<hh', uc.mem_read(pointer, 4))
            map_calls.append(pair)
            probe.write(cell+0x24, '<hh', *pair)
            result = cell
        else:
            result = terrain
        uc.reg_write(UC_X86_REG_EAX, result & 0xFFFFFFFF)
        uc.reg_write(UC_X86_REG_ESP, sp+8)
        uc.reg_write(UC_X86_REG_EIP, struct.unpack('<I', uc.mem_read(sp, 4))[0])
    uc.hook_add(UC_HOOK_CODE, external)
    records = []
    for x, y, airborne, removing in itertools.product(
            (-513, -256, -255, -1, 0, 255, 256, 8388608),
            (-256, -1, 0, 255, 256, 512), (False, True), (False, True)):
        position = (x, y, 100)
        expected = homing_lost_target_cell(position, airborne, removing)
        probe.write(coords, '<iii', *position)
        probe.write(target+0x20, '<i', airborne)
        probe.write(0xA8E7AC, '<i', removing)
        for mode in ('lose', 'removed'):
            probe.write(bullet+0x10C, '<I', target)
            probe.write(stack, '<I', 0x10000000)
            uc.reg_write(UC_X86_REG_ECX, bullet)
            uc.reg_write(UC_X86_REG_ESI, bullet)
            uc.reg_write(UC_X86_REG_EDI, target)
            uc.reg_write(UC_X86_REG_EBX, 0)
            uc.reg_write(UC_X86_REG_ESP, stack)
            map_calls.clear()
            uc.emu_start(0x468430 if mode == 'lose' else 0x468509,
                         0x10000000 if mode == 'lose' else 0x4685A2, count=10000)
            actual = struct.unpack('<I', uc.mem_read(bullet+0x10C, 4))[0]
            assert actual == (cell if expected is not None else 0)
            assert map_calls == ([expected] if expected is not None else [])
            assert uc.reg_read(UC_X86_REG_ESP) == stack+(4 if mode == 'lose' else 0)
            records.append(dict(position=position, airborne=airborne, removing=removing,
                                mode=mode, result=expected))
    coordinate_records = []
    probe.write(cell, '<I', 0x7E4EEC)  # Actual Cell vtable from constructor 0x47BD5C.
    for pair, terrain, bridge in itertools.product(
            ((0, 0), (1, 2), (-1, -2), (-32768, 32767)), (-100, 0, 104), (0, 416)):
        probe.write(cell+0x24, '<hh', *pair)
        probe.write(cell+0x140, '<I', 0x100 if bridge else 0)
        probe.write(0x89E7B4, '<i', bridge)
        probe.write(stack, '<II', 0x10000000, out)
        uc.reg_write(UC_X86_REG_ECX, cell)
        uc.reg_write(UC_X86_REG_ESP, stack)
        uc.emu_start(0x486890, 0x10000000, count=10000)
        actual = struct.unpack('<iii', uc.mem_read(out, 12))
        assert actual == homing_cell_coords(pair, terrain, bridge)
        assert uc.reg_read(UC_X86_REG_ESP) == stack+8
        coordinate_records.append(dict(cell=pair, terrain=terrain, bridge=bridge, position=actual))
    (ROOT/'zizouqi/evidence/engine/homing-target-loss-probe.json').write_text(json.dumps(dict(
        sha256=hashlib.sha256(probe.raw).hexdigest(),
        scope='Original LoseTarget, removal-notification target branch, empty-cell initializer, '
              'Cell +0x58 and actual +0x48; map/terrain and target virtuals are explicit fixtures',
        records=records, coordinates=coordinate_records), indent=2)+'\n', encoding='utf-8')
    print(f'{len(records)} target-loss and {len(coordinate_records)} cell-coordinate current-EXE cases matched')


if __name__ == '__main__':
    main()
