"""Compare homing FireAt launch, MoveTo normalization and lock initialization."""
import hashlib
import itertools
import json
import struct
from random import Random

import pefile
from capstone import Cs, CS_ARCH_X86, CS_MODE_32
from unicorn.x86_const import (UC_X86_REG_EBP, UC_X86_REG_EBX, UC_X86_REG_EDI,
                               UC_X86_REG_ESI, UC_X86_REG_ESP)

from .damage_probe import DamageProbe
from zizouqi.assets import ROOT
from zizouqi.homing import homing_fireat_velocity, homing_move_to_velocity, HomingSpeed


def main():
    probe = DamageProbe(ROOT/'gamemd.exe')
    uc, stack = probe.emulator, 0x30010000
    weapon, projectile, firer, vtable, typ, bullet, frame, heading_ptr = (
        0x20005000, 0x20006000, 0x20007000, 0x20008000, 0x20009000,
        0x2000A000, 0x2000B000, 0x2000C000)
    probe.write(weapon+0xA0, '<I', projectile)
    probe.write(bullet+0xAC, '<I', projectile)
    probe.write(firer, '<I', vtable)
    probe.write(vtable+0x84, '<I', 0x10000100)
    probe.write(vtable+0x308, '<I', 0x10000110)
    uc.mem_write(0x10000100, b'\xb8'+struct.pack('<I', typ)+b'\xc3')
    uc.mem_write(0x10000110, b'\xb8'+struct.pack('<I', heading_ptr)+b'\xc2\x04\x00')
    cases = []
    for speed, delta, heading, rot in itertools.product((0, 1, 20, 40, 102),
            ((1, 0, 0), (512, 0, -200), (512, 0, -201), (512, 0, 200), (512, 0, 201),
             (-1024, 512, 800), (256, -512, -800), (0, 0, 500)),
            (0, 8192, 16383, 16384, 32768, 49152, 65535), (1, 40)):
        probe.write(heading_ptr, '<I', heading)
        probe.write(projectile+0x2DC, '<i', rot)
        probe.write(projectile+0x2C0, '<B', 0)
        probe.write(projectile+0x29B, '<B', 0)
        probe.write(projectile+0x29C, '<B', 0)
        probe.write(projectile+0x236, '<B', 0)
        probe.write(typ+0x6A4, '<i', 0)
        probe.write(firer+0x2B4, '<I', 0)
        probe.write(stack+0x94, '<iii', *delta)
        probe.write(stack+0x28, '<i', speed)
        probe.write(stack+0x3C, '<I', bullet)
        probe.write(stack+0x68, '<I', projectile)
        probe.write(weapon+0xA8, '<i', speed)
        uc.reg_write(UC_X86_REG_EBX, weapon)
        uc.reg_write(UC_X86_REG_ESI, firer)
        uc.reg_write(UC_X86_REG_EDI, delta[2] & 0xFFFFFFFF)
        uc.reg_write(UC_X86_REG_EBP, frame)
        uc.reg_write(UC_X86_REG_ESP, stack)
        probe.trace = []
        uc.emu_start(0x6FE947, 0x6FF000, count=100000)
        actual = struct.unpack('<ddd', uc.mem_read(stack+0x50, 24))
        expected = homing_fireat_velocity(speed, delta, heading, rot)
        assert actual == expected, dict(speed=speed, delta=delta, heading=heading, actual=actual, expected=expected)
        assert uc.reg_read(UC_X86_REG_ESP) == stack
        probe.write(bullet+0xE8, '<ddd', *actual)
        uc.reg_write(UC_X86_REG_EBX, bullet)
        uc.emu_start(0x468A98, 0x468B5D, count=10000)
        normalized = struct.unpack('<ddd', uc.mem_read(bullet+0xE8, 24))
        expected_normalized = homing_move_to_velocity(expected)
        assert normalized == expected_normalized, (actual, normalized, expected_normalized)
        assert uc.reg_read(UC_X86_REG_ESP) == stack
        cases.append(dict(speed=speed, delta=delta, heading=heading, rot=rot,
                          actual=actual, expected=expected, actual_normalized=normalized,
                          expected_normalized=expected_normalized))
    rng = Random(0x468A98)
    normalization_inputs = [(0., 0., 0.), (1., 0., 0.), (0., 0., -1.), (20.5, -12.7, 50.)]
    normalization_inputs.extend(tuple(rng.uniform(-100, 100) for _ in range(3)) for _ in range(100))
    normalization_cases = []
    for velocity in normalization_inputs:
        probe.write(bullet+0xE8, '<ddd', *velocity)
        uc.reg_write(UC_X86_REG_EBX, bullet)
        uc.reg_write(UC_X86_REG_ESP, stack)
        uc.emu_start(0x468A98, 0x468B5D, count=10000)
        actual = struct.unpack('<ddd', uc.mem_read(bullet+0xE8, 24))
        expected = homing_move_to_velocity(velocity)
        assert actual == expected, (velocity, actual, expected)
        assert uc.reg_read(UC_X86_REG_ESP) == stack
        normalization_cases.append(dict(velocity=velocity, actual=actual, expected=expected))
    # The constructor's local initialization block has no external calls.
    uc.reg_write(UC_X86_REG_ESI, bullet)
    uc.reg_write(UC_X86_REG_EBX, 0)
    probe.write(bullet+0x105, '<B', 0)
    probe.write(bullet+0x108, '<i', -123)
    uc.emu_start(0x4663A8, 0x4663D1, count=100)
    lock, counter = bool(uc.mem_read(bullet+0x105, 1)[0]), struct.unpack('<i', uc.mem_read(bullet+0x108, 4))[0]
    assert (lock, counter) == (HomingSpeed().course_locked, HomingSpeed().lock_counter)
    pe, decoder = pefile.PE(data=probe.raw), Cs(CS_ARCH_X86, CS_MODE_32)
    instructions = {}
    for name, address, size in (('FireAt', 0x6FE947, 0x6B9),
                                 ('MoveTo', 0x468A98, 0xC5), ('lock_init', 0x4663A8, 0x29)):
        instructions[name] = [dict(address=hex(i.address), bytes=i.bytes.hex(),
                                  instruction=i.mnemonic+' '+i.op_str)
                              for i in decoder.disasm(pe.get_data(address-0x400000, size), address)]
    (ROOT/'zizouqi/evidence/engine/homing-launch-probe.json').write_text(json.dumps(dict(
        sha256=hashlib.sha256(probe.raw).hexdigest(), fpu_control_word='0xE7F',
        scope='Connected normal nonarcing homing FireAt and positive-ROT MoveTo normalization; '
              'unit/type/heading callbacks and final delta supplied; excludes FLH/scatter, radial/'
              'dropping/vertical/arcing and building-height override; constructor local lock initialization',
        lock_init=dict(course_locked=lock, counter=counter), instructions=instructions, cases=cases,
        normalization_cases=normalization_cases), indent=2)+'\n', encoding='utf-8')
    print(f'{len(cases)} current-EXE homing launch/MoveTo cases and lock initialization matched')
    print(f'{len(normalization_cases)} additional zero/axis/random MoveTo normalization cases matched')


if __name__ == '__main__':
    main()
