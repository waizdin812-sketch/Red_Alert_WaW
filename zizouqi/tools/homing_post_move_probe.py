"""Execute Bullet post-move collision with explicit virtual/map fixtures."""
import hashlib
import itertools
import json
import struct

from unicorn import UC_HOOK_CODE
from unicorn.x86_const import UC_X86_REG_EAX, UC_X86_REG_ECX, UC_X86_REG_EIP, UC_X86_REG_ESP

from .damage_probe import DamageProbe
from zizouqi.assets import ROOT
from zizouqi.homing import homing_post_move_contact


def main():
    probe = DamageProbe(ROOT/'gamemd.exe')
    uc, stack = probe.emulator, 0x30010000
    bullet, projectile, target, cell = 0x20005000, 0x20006000, 0x20007000, 0x20008000
    bv, tv, cv, coords = 0x20009000, 0x2000A000, 0x2000B000, 0x2000C000
    probe.write(bullet, '<I', bv)
    probe.write(bullet+0xAC, '<I', projectile)
    probe.write(target, '<I', tv)
    probe.write(cell, '<I', cv)
    callbacks = ((bv+0x1C8, 0x10000100, bullet+0xA4, False),
                 (tv+0x58, 0x10000120, None, True),
                 (tv+0x54, 0x10000140, target+0x20, False),
                 (cv+0x50, 0x10000160, cell+0x20, False))
    for slot, address, value_address, cleanup in callbacks:
        probe.write(slot, '<I', address)
        code = (b'\xb8'+struct.pack('<I', coords) if value_address is None else
                b'\xa1'+struct.pack('<I', value_address))
        uc.mem_write(address, code+(b'\xc2\x04\x00' if cleanup else b'\xc3'))
    distance = 0
    calls = []

    def external(uc, address, size, data):
        if address in (0x565730, 0x5F6360):
            sp = uc.reg_read(UC_X86_REG_ESP)
            calls.append(hex(address))
            uc.reg_write(UC_X86_REG_EAX, cell if address == 0x565730 else distance & 0xFFFFFFFF)
            uc.reg_write(UC_X86_REG_ESP, sp+8)
            uc.reg_write(UC_X86_REG_EIP, struct.unpack('<I', uc.mem_read(sp, 4))[0])
    uc.hook_add(UC_HOOK_CODE, external)
    probe.write(0x89DE70, '<i', 104)
    records = []
    for height, valid, aa, ag, level, floor, airborne, distance in itertools.product(
            (-417, -416, -415, -1, 0, 1, 100), (False, True), (False, True),
            (False, True), (False, True), (False, True), (False, True), (127, 128, 129)):
        position, aim = (1000, 2000, height), (1100, 2050, 50) if valid else None
        probe.write(bullet+0x9C, '<iii', *position)
        probe.write(bullet+0x10C, '<I', target if valid else 0)
        probe.write(coords, '<iii', *(aim or (0, 0, 0)))
        probe.write(target+0x20, '<i', airborne)
        probe.write(cell+0x20, '<i', floor)
        probe.write(projectile+0x296, '<B', 0)
        probe.write(projectile+0x298, '<B', 0)
        probe.write(projectile+0x29D, '<B', level)
        probe.write(projectile+0x2A3, '<BB', aa, ag)
        probe.write(stack, '<II', 0x10000000, coords+0x20)
        uc.reg_write(UC_X86_REG_ESP, stack)
        uc.reg_write(UC_X86_REG_ECX, bullet)
        calls.clear()
        uc.emu_start(0x468BB0, 0x10000000, count=10000)
        actual = bool(uc.reg_read(UC_X86_REG_EAX) & 255)
        expected = homing_post_move_contact(position, height, aim, aa, ag, level,
            floor, airborne, distance)
        assert actual == expected, (height, valid, aa, ag, level, floor, airborne, distance)
        assert uc.reg_read(UC_X86_REG_ESP) == stack+8
        assert struct.unpack('<iii', uc.mem_read(coords+0x20, 12)) == position
        records.append(dict(position=position, target=aim, aa=aa, ag=ag, level=level,
            floor=floor, airborne=airborne, distance=distance, contact=actual, calls=list(calls)))
    (ROOT/'zizouqi/evidence/engine/homing-post-move-probe.json').write_text(json.dumps(dict(
        sha256=hashlib.sha256(probe.raw).hexdigest(),
        scope='Complete 0x468BB0 with SubjectToCliffs/Walls false; virtual queries and map '
              'lookup/distance are fixtures; obstacle algorithm and subsequent damage excluded',
        records=records), indent=2)+'\n', encoding='utf-8')
    print(f'{len(records)} current-EXE post-move collision cases matched')


if __name__ == '__main__':
    main()
