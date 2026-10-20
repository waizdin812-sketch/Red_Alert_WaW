"""Execute the complete guidance function, including invalid-target movement."""
import hashlib
import itertools
import json
import struct
from random import Random

from unicorn import UC_HOOK_CODE
from unicorn.x86_const import (UC_X86_REG_EAX, UC_X86_REG_ECX, UC_X86_REG_EDX,
                               UC_X86_REG_EIP, UC_X86_REG_ESP)

from .damage_probe import DamageProbe
from zizouqi.assets import ROOT
from zizouqi.homing import homing_guidance


def main():
    probe = DamageProbe(ROOT/'gamemd.exe')
    uc = probe.emulator
    stack, position_ptr, velocity_ptr, target_ptr, turn_ptr, cell_ptr = (
        0x30010000, 0x20005000, 0x20006000, 0x20007000, 0x20008000, 0x20009000)
    invalid = (-2147483648,)*3
    probe.write(0xABEF10, '<iii', *invalid)
    probe.write(0xABEF44, '<i', 416)
    probe.write(0xABEF50, '<i', 104)
    queries = []
    ground = 0

    def terrain_fixture(emulator, address, size, data):
        if address in (0x578080, 0x565730):
            sp = emulator.reg_read(UC_X86_REG_ESP)
            ret, point = struct.unpack('<II', emulator.mem_read(sp, 8))
            queries.append((hex(address), struct.unpack('<iii', emulator.mem_read(point, 12))))
            emulator.reg_write(UC_X86_REG_EAX, ground & 0xFFFFFFFF if address == 0x578080 else cell_ptr)
            emulator.reg_write(UC_X86_REG_ESP, sp+8)
            emulator.reg_write(UC_X86_REG_EIP, ret)
    uc.hook_add(UC_HOOK_CODE, terrain_fixture)
    vectors = ((1., 0., 0.), (0., 0., 0.), (0., 0., 40.), (0., 0., -40.),
               (20.5, -12.7, 2.3), (-.125, .875, -100.))
    inputs = [dict(position=(2048, 2048, 100), velocity=velocity, target=target,
                   turn=turn, flags=flags, ground=0, bridge=False)
              for velocity, target, turn, flags in itertools.product(vectors,
                  (None, (4096, 2048, 0), (2100, 2100, 400)), (0, 256, 5120, 32768),
                  itertools.product((False, True), repeat=4))]
    rng = Random(0x5B20F0)
    for _ in range(500):
        inputs.append(dict(position=tuple(rng.randrange(-8192, 8193) for _ in range(3)),
                           velocity=tuple(rng.uniform(-100, 100) for _ in range(3)),
                           target=None if rng.randrange(4) == 0 else tuple(rng.randrange(-8192, 8193) for _ in range(3)),
                           turn=rng.randrange(65536), flags=tuple(bool(rng.randrange(2)) for _ in range(4)),
                           ground=rng.choice((-104, 0, 104, 208)), bridge=bool(rng.randrange(2))))
    cases = []
    for case in inputs:
        position, velocity, target, turn = (case[key] for key in ('position', 'velocity', 'target', 'turn'))
        ground = case['ground']
        probe.write(position_ptr, '<iii', *position)
        probe.write(velocity_ptr, '<ddd', *velocity)
        probe.write(target_ptr, '<iii', *(target if target is not None else invalid))
        probe.write(turn_ptr, '<I', turn)
        probe.write(cell_ptr+0x140, '<I', 256 if case['bridge'] else 0)
        probe.write(stack, '<7I', 0x10000000, target_ptr, turn_ptr, *case['flags'])
        uc.reg_write(UC_X86_REG_ESP, stack)
        uc.reg_write(UC_X86_REG_ECX, position_ptr)
        uc.reg_write(UC_X86_REG_EDX, velocity_ptr)
        probe.trace = []
        queries.clear()
        uc.emu_start(0x5B20F0, 0x10000000, count=100000)
        result = uc.reg_read(UC_X86_REG_EAX)
        result = result if result < 0x80000000 else result-0x100000000
        actual = (struct.unpack('<iii', uc.mem_read(position_ptr, 12)),
                  struct.unpack('<ddd', uc.mem_read(velocity_ptr, 24)),
                  result)
        expected_queries = []
        def terrain(point):
            expected_queries.extend((('0x578080', point), ('0x565730', point)))
            return ground+(416 if case['bridge'] else 0)
        expected = homing_guidance(position, velocity, target, turn, terrain, *case['flags'])
        assert actual == expected, dict(case, actual=actual, expected=expected)
        assert queries == expected_queries, dict(case, queries=queries, expected=expected_queries)
        assert uc.reg_read(UC_X86_REG_ESP) == stack+28
        cases.append(dict(case, actual=actual, expected=expected, queries=list(queries)))
    (ROOT/'zizouqi/evidence/engine/homing-full-probe.json').write_text(json.dumps(dict(
        sha256=hashlib.sha256(probe.raw).hexdigest(), fpu_control_word='0xE7F',
        scope='Complete original 0x5B20F0, including both movement orders, invalid target, '
              'terrain/bridge fixtures and proximity return; excludes bullet caller and detonation',
        cases=cases), indent=2)+'\n', encoding='utf-8')
    print(f'{len(cases)} current-EXE complete homing guidance cases matched')


if __name__ == '__main__':
    main()
