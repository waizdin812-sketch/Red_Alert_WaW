"""Compare the original post-guidance contact gate and target snap."""
import hashlib
import itertools
import json
import struct

from unicorn.x86_const import UC_X86_REG_EBP, UC_X86_REG_EBX, UC_X86_REG_ESP

from .damage_probe import DamageProbe
from zizouqi.assets import ROOT
from zizouqi.homing import homing_proximity


def main():
    probe = DamageProbe(ROOT/'gamemd.exe')
    uc, stack = probe.emulator, 0x30010000
    bullet, projectile, vtable, stub = 0x20005000, 0x20006000, 0x20008000, 0x10000100
    probe.write(bullet, '<I', vtable)
    probe.write(bullet+0xAC, '<I', projectile)
    probe.write(vtable+0x1C8, '<I', stub)
    uc.mem_write(stub, b'\xa1'+struct.pack('<I', bullet+0xA4)+b'\xc3')
    sentinel = struct.unpack('<iii', uc.mem_read(0x89DE30, 12))
    records = []
    for velocity, distance, height, airburst, valid in itertools.product(
            ((0., 0., 0.), (40., 0., 0.), (0., -40., 0.), (6., 8., 0.),
             (1., 2., 3.), (0., 0., 40.)),
            (-1, 0, 1, 4, 5, 6, 19, 20, 21, 100), (-1, 0, 1, 100),
            (False, True), (False, True)):
        position = (1000, 2000, 3000)
        target = (1200, 2100, 40) if valid else None
        probe.write(bullet+0xE8, '<ddd', *velocity)
        probe.write(projectile+0x294, '<B', airburst)
        probe.write(bullet+0xA4, '<i', height)
        probe.write(stack+0x10, '<i', distance)
        probe.write(stack+0x18, '<B', 0)
        probe.write(stack+0x20, '<i', 0)
        probe.write(stack+0x24, '<iii', *position)
        probe.write(stack+0x30, '<iii', *(target if valid else sentinel))
        uc.reg_write(UC_X86_REG_EBP, bullet)
        uc.reg_write(UC_X86_REG_EBX, bullet+0xE8)
        uc.reg_write(UC_X86_REG_ESP, stack)
        uc.emu_start(0x466DB1, 0x466E6B, count=10000)
        actual = (struct.unpack('<iii', uc.mem_read(stack+0x24, 12)),
                  bool(uc.mem_read(stack+0x18, 1)[0]))
        expected = homing_proximity(position, velocity, distance, height, target, airburst)
        assert actual == expected, (velocity, distance, height, airburst, valid, actual, expected)
        assert struct.unpack('<i', uc.mem_read(stack+0x20, 4))[0] == int(actual[1])
        assert uc.reg_read(UC_X86_REG_ESP) == stack
        records.append(dict(velocity=velocity, distance=distance, height=height,
                            airburst=airburst, target=target, position=actual[0], contact=actual[1]))
    (ROOT/'zizouqi/evidence/engine/homing-proximity-probe.json').write_text(
        json.dumps(dict(sha256=hashlib.sha256(probe.raw).hexdigest(),
            scope='Original 0x466DB1..0x466E6B; virtual height is an explicit fixture; '
                  'later map collision, Arm and detonation excluded', records=records), indent=2)+'\n',
        encoding='utf-8')
    print(f'{len(records)} current-EXE homing proximity/contact cases matched')


if __name__ == '__main__':
    main()
