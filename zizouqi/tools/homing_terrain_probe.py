"""Compare connected orientation and terrain strategy against original code."""
import hashlib
import itertools
import json
import struct
from random import Random

from unicorn import UC_HOOK_CODE
from unicorn.x86_const import (UC_X86_REG_EAX, UC_X86_REG_EBP, UC_X86_REG_EBX,
                               UC_X86_REG_EIP, UC_X86_REG_ESI, UC_X86_REG_ESP)

from .damage_probe import DamageProbe
from zizouqi.assets import ROOT
from zizouqi.homing import homing_guidance_orientation


def main():
    probe = DamageProbe(ROOT/'gamemd.exe')
    uc = probe.emulator
    stack, velocity_ptr, frame, turn_ptr, position_ptr, cell_ptr = (
        0x30010000, 0x20005000, 0x20006000, 0x20007000, 0x20008000, 0x20009000)
    queries = []
    ground = 0

    def terrain_fixture(emulator, address, size, data):
        if address in (0x578080, 0x565730):
            sp = emulator.reg_read(UC_X86_REG_ESP)
            return_address, point = struct.unpack('<II', emulator.mem_read(sp, 8))
            queries.append((hex(address), struct.unpack('<iii', emulator.mem_read(point, 12))))
            emulator.reg_write(UC_X86_REG_EAX, ground & 0xFFFFFFFF if address == 0x578080 else cell_ptr)
            emulator.reg_write(UC_X86_REG_ESP, sp+8)
            emulator.reg_write(UC_X86_REG_EIP, return_address)
    uc.hook_add(UC_HOOK_CODE, terrain_fixture)
    inputs = []
    # Thresholds are supplied independently to cover both distance decisions.
    for distance, height, flags in itertools.product(
            (767, 768, 769, 1536, 1537, 2048),
            (0, 260, 468, 500, 520, 540, 572, 1040),
            itertools.product((False, True), repeat=4)):
        inputs.append(dict(position=(2048, 2048, height), velocity=(20.5, -12.7, 2.3),
                           delta=(2048., 1024., -100.), turn=5120,
                           horizontal_distance=distance, target_distance=2048,
                           flags=flags, ground=0, bridge=False))
    rng = Random(0x5B2627)
    for _ in range(500):
        inputs.append(dict(position=(2048, 2048, rng.randrange(-100, 2000)),
                           velocity=tuple(rng.uniform(-50, 50) for _ in range(3)),
                           delta=tuple(float(rng.randrange(-4096, 4097)) for _ in range(3)),
                           turn=rng.choice((0, 1, 256, 383, 384, 512, 8192, 32767, 32768, 65535)),
                           horizontal_distance=rng.randrange(4097), target_distance=rng.randrange(8193),
                           flags=tuple(bool(rng.randrange(2)) for _ in range(4)),
                           ground=rng.choice((-104, 0, 104, 208)), bridge=bool(rng.randrange(2))))
    cases = []
    for case in inputs:
        ground = case['ground']
        position, velocity, delta, turn = (case[key] for key in ('position', 'velocity', 'delta', 'turn'))
        aircraft, airburst, very_high, level = case['flags']
        probe.write(velocity_ptr, '<ddd', *velocity)
        probe.write(position_ptr, '<iii', *position)
        probe.write(stack+0x34, '<I', velocity_ptr)
        probe.write(stack+0x38, '<i', case['horizontal_distance'])
        probe.write(stack+0x48, '<i', case['target_distance'])
        probe.write(stack+0x80, '<ddd', *delta)
        probe.write(frame+0xC, '<I', turn_ptr)
        probe.write(frame+0x10, '<IIII', *case['flags'])
        probe.write(turn_ptr, '<I', turn)
        probe.write(cell_ptr+0x140, '<I', 256 if case['bridge'] else 0)
        probe.write(0xABEF44, '<i', 416)
        probe.write(0xABEF50, '<i', 104)
        uc.reg_write(UC_X86_REG_ESP, stack)
        uc.reg_write(UC_X86_REG_EBP, frame)
        uc.reg_write(UC_X86_REG_ESI, velocity_ptr)
        uc.reg_write(UC_X86_REG_EBX, position_ptr)
        queries.clear()
        probe.trace = []
        uc.emu_start(0x5B2493, 0x5B28F1, count=30000)
        actual = (struct.unpack('<iii', uc.mem_read(position_ptr, 12)),
                  struct.unpack('<ddd', uc.mem_read(velocity_ptr, 24)))
        expected_queries = []
        def expected_terrain(point):
            expected_queries.extend((('0x578080', point), ('0x565730', point)))
            return ground+(416 if case['bridge'] else 0)
        expected = homing_guidance_orientation(position, velocity, delta, turn,
            case['horizontal_distance'], case['target_distance'], expected_terrain,
            aircraft, airburst, very_high, level)
        assert actual == expected, dict(case, actual=actual, expected=expected)
        assert queries == expected_queries, dict(case, queries=queries, expected=expected_queries)
        assert uc.reg_read(UC_X86_REG_ESP) == stack
        cases.append(dict(case, actual=actual, expected=expected, queries=list(queries)))
    (ROOT/'zizouqi/evidence/engine/homing-terrain-probe.json').write_text(json.dumps(dict(
        sha256=hashlib.sha256(probe.raw).hexdigest(), fpu_control_word='0xE7F',
        scope='Continuous original 0x5B2493..0x5B28F1; map callbacks supplied explicitly; '
              'includes query coordinates, bridge correction, height adjustment and reconstructed velocity; '
              'excludes prior movement/distance calculation, invalid target and collision',
        cases=cases), indent=2)+'\n', encoding='utf-8')
    print(f'{len(cases)} current-EXE connected homing terrain cases matched')


if __name__ == '__main__':
    main()
