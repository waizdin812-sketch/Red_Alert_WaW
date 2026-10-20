"""Execute original lost-target altitude and bridge-crossing branches."""
import hashlib
import itertools
import json
import struct

from unicorn import UC_HOOK_CODE
from unicorn.x86_const import (UC_X86_REG_EAX, UC_X86_REG_EBP, UC_X86_REG_EDI,
                              UC_X86_REG_EIP, UC_X86_REG_ESP)

from .damage_probe import DamageProbe
from zizouqi.assets import ROOT
from zizouqi.homing import homing_safety_contact, homing_bridge_crossing


def main():
    probe = DamageProbe(ROOT/'gamemd.exe')
    uc, stack = probe.emulator, 0x30010000
    bullet, vtable, stub = 0x20005000, 0x20008000, 0x10000100
    current_cell, old_cell = 0x20009000, 0x2000A000
    probe.write(bullet, '<I', vtable)
    probe.write(vtable+0x1C8, '<I', stub)
    uc.mem_write(stub, b'\xa1'+struct.pack('<I', bullet+0xA4)+b'\xc3')
    sentinel = struct.unpack('<iii', uc.mem_read(0x89DE30, 12))
    map_calls = []
    terrain = 0

    def external(uc, address, size, data):
        if address in (0x565730, 0x578080):
            sp = uc.reg_read(UC_X86_REG_ESP)
            pointer = struct.unpack('<I', uc.mem_read(sp+4, 4))[0]
            map_calls.append((hex(address), struct.unpack('<iii', uc.mem_read(pointer, 12))))
            uc.reg_write(UC_X86_REG_EAX, old_cell if address == 0x565730 else terrain & 0xFFFFFFFF)
            uc.reg_write(UC_X86_REG_ESP, sp+8)
            uc.reg_write(UC_X86_REG_EIP, struct.unpack('<I', uc.mem_read(sp, 4))[0])
    uc.hook_add(UC_HOOK_CODE, external)
    safety = []
    for valid, altitude, height in itertools.product(
            (False, True), (-1, 0, 750, 1000), (-1, 0, 1, 749, 750, 751, 1000)):
        target = (100, 200, 300) if valid else None
        probe.write(stack+0x30, '<iii', *(target if valid else sentinel))
        probe.write(stack+0x18, '<B', 0)
        probe.write(stack+0x20, '<i', 0)
        probe.write(bullet+0xA4, '<i', height)
        probe.write(0x20001000+0x5A0, '<i', altitude)
        uc.reg_write(UC_X86_REG_EBP, bullet)
        uc.reg_write(UC_X86_REG_EDI, 1)
        uc.reg_write(UC_X86_REG_ESP, stack)
        uc.emu_start(0x466E6B, 0x466EB6, count=10000)
        expected = homing_safety_contact(target, height, altitude)
        assert bool(uc.mem_read(stack+0x18, 1)[0]) == expected
        assert struct.unpack('<i', uc.mem_read(stack+0x20, 4))[0] == int(expected)
        safety.append(dict(target=target, altitude=altitude, height=height, contact=expected))
    bridges = []
    for current_bridge, previous_bridge, pending, terrain, offset, old_delta, new_delta in itertools.product(
            (False, True), (False, True), (False, True), (-100, 0, 300), (0, 416),
            (-1, 0, 1), (-1, 0, 1)):
        plane = terrain+offset
        previous, position = (100, 200, plane+old_delta), (110, 210, plane+new_delta)
        probe.write(current_cell+0x140, '<I', 0x100 if current_bridge else 0)
        probe.write(old_cell+0x140, '<I', 0x100 if previous_bridge else 0)
        probe.write(stack+0x64, '<I', current_cell)
        probe.write(stack+0x24, '<iii', *position)
        probe.write(stack+0x44, '<iii', *previous)
        probe.write(stack+0x18, '<B', 0)
        probe.write(stack+0x20, '<i', pending)
        probe.write(0x89DE64, '<i', offset)
        uc.reg_write(UC_X86_REG_ESP, stack)
        map_calls.clear()
        uc.emu_start(0x467032, 0x467B7A, count=10000)
        expected_position, hit = homing_bridge_crossing(position, previous,
            current_bridge, previous_bridge, terrain, offset, pending)
        assert struct.unpack('<iii', uc.mem_read(stack+0x24, 12)) == expected_position
        assert bool(uc.mem_read(stack+0x18, 1)[0]) == hit
        assert struct.unpack('<i', uc.mem_read(stack+0x20, 4))[0] == int(pending or hit)
        expected_calls = []
        if not pending:
            if not current_bridge:
                expected_calls.append(('0x565730', previous))
            if current_bridge or previous_bridge:
                expected_calls.append(('0x578080', position))
        assert map_calls == expected_calls, (map_calls, expected_calls)
        assert uc.reg_read(UC_X86_REG_ESP) == stack
        bridges.append(dict(previous=previous, position=position, current_bridge=current_bridge,
            previous_bridge=previous_bridge, pending=pending, terrain=terrain, offset=offset,
            result=expected_position, contact=hit, map_calls=list(map_calls)))
    (ROOT/'zizouqi/evidence/engine/homing-collision-probe.json').write_text(json.dumps(dict(
        sha256=hashlib.sha256(probe.raw).hexdigest(),
        scope='Original safety-altitude and bridge branches; height and map callbacks are fixtures; '
              'location writeback, general object collision and detonation excluded',
        safety=safety, bridges=bridges), indent=2)+'\n', encoding='utf-8')
    print(f'{len(safety)} safety-altitude and {len(bridges)} bridge-crossing current-EXE cases matched')


if __name__ == '__main__':
    main()
