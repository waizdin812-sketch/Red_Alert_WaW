"""Execute current EXE GetFLH with explicit locomotor/virtual-query fixtures."""
import hashlib
import itertools
import json
import struct

import pefile
from capstone import Cs, CS_ARCH_X86, CS_MODE_32
from unicorn.x86_const import UC_X86_REG_EAX, UC_X86_REG_ECX, UC_X86_REG_ESP

from .damage_probe import DamageProbe
from zizouqi.assets import ROOT
from zizouqi.geometry import IDENTITY, effective_flh_burst, flat_draw_matrix, muzzle_coords


def main():
    probe = DamageProbe(ROOT/'gamemd.exe')
    emulator, stack = probe.emulator, 0x30010000
    unit, unit_type, vtable, weapon, direction, render, locomotor, loc_vtable, matrix_ptr, output = (
        0x20005000, 0x20006000, 0x20007000, 0x20008000, 0x20009000,
        0x2000A000, 0x2000B000, 0x2000C000, 0x2000D000, 0x2000E000)
    probe.write(unit, '<I', vtable)
    probe.write(locomotor, '<I', loc_vtable)
    for offset, target, address, cleanup in (
            (0x84, unit_type, 0x10000100, 0), (0x3F8, weapon, 0x10000110, 4),
            (0x2A8, direction, 0x10000120, 4), (0xAC, render, 0x10000130, 4)):
        probe.write(vtable+offset, '<I', address)
        emulator.mem_write(address, b'\xb8'+struct.pack('<I', target)+
                           (b'\xc2'+struct.pack('<H', cleanup) if cleanup else b'\xc3'))
    probe.write(loc_vtable+0x24, '<I', 0x10000140)
    emulator.mem_write(0x10000140, b'\xb8'+struct.pack('<I', matrix_ptr)+b'\xc2\x0c\x00')
    probe.write(unit+0x14, '<I', 4)
    probe.write(unit_type+0x58D, '<B', 0)
    probe.write(unit+0x2EC, '<i', -1)
    probe.write(unit+0x388, '<IIiiiI', 8192, 8192, -1, 0, 0, 0)
    probe.write(0xA8ED84, '<i', 100)
    position = (1536, 2048, 0)
    probe.write(render, '<iii', *position)
    matrices = (None, IDENTITY,
        (.8, -.6, 0., 0., .6, .8, 0., 0., 0., 0., 1., 0.),
        (1., 0., .25, 12.5, 0., .75, -.25, -4.5, 0., .25, 1., 3.5))
    cases = []
    for angle, flh, matrix, turret_offset, burst in itertools.product(
            range(0, 65536, 2048), ((150, 0, 100), (240, 25, 85), (-50, -30, -10)),
            matrices, (0, 50), (0, 1)):
        if matrix is not None:
            probe.write(matrix_ptr, '<12f', *matrix)
            matrix = struct.unpack('<12f', emulator.mem_read(matrix_ptr, 48))
        probe.write(unit+0x674, '<I', locomotor if matrix is not None else 0)
        probe.write(unit_type+0x720, '<i', turret_offset)
        probe.write(unit+0x3B8, '<i', burst)
        probe.write(weapon+4, '<iii', *flh)
        probe.write(direction, '<I', angle)
        probe.write(stack, '<IIIiii', 0x10000000, output, 0, 0, 0, 0)
        emulator.reg_write(UC_X86_REG_ECX, unit)
        emulator.reg_write(UC_X86_REG_ESP, stack)
        probe.trace = []
        emulator.emu_start(0x6F3AD0, 0x10000000, count=100000)
        assert emulator.reg_read(UC_X86_REG_ESP) == stack+24, probe.trace[-10:]
        assert emulator.reg_read(UC_X86_REG_EAX) == output
        actual = struct.unpack('<iii', emulator.mem_read(output, 12))
        expected = muzzle_coords(position, flh, angle, draw_matrix=matrix,
            body_angle=8192, turret_offset=turret_offset, burst_index=burst)
        case = dict(position=position, flh=flh, weapon_angle=angle, body_angle=8192,
                    draw_matrix=matrix, turret_offset=turret_offset, burst_index=burst,
                    actual=actual, expected=expected)
        assert actual == expected, case
        cases.append(case)
    locomotor_cases = []
    probe.write(unit+0x674, '<I', locomotor)
    probe.write(locomotor+8, '<I', unit)
    # Flat arena: no ramp transition, pitch or roll. Both original Draw_Matrix
    # implementations execute; no terrain matrix return is substituted.
    for method, body_angle, relative, flh, turret_offset, burst in itertools.product(
            (0x55A730, 0x4AFF60), range(0, 65536, 2048), (-8192, 0, 16384),
            ((150, 0, 100), (240, 25, 85)), (0, 50), (0, 1)):
        angle = (body_angle+relative) & 65535
        probe.write(loc_vtable+0x24, '<I', method)
        probe.write(unit+0x388, '<IIiiiI', body_angle, body_angle, -1, 0, 0, 0)
        probe.write(unit_type+0x720, '<i', turret_offset)
        probe.write(unit+0x3B8, '<i', burst)
        probe.write(weapon+4, '<iii', *flh)
        probe.write(direction, '<I', angle)
        probe.write(stack, '<IIIiii', 0x10000000, output, 0, 0, 0, 0)
        emulator.reg_write(UC_X86_REG_ECX, unit)
        emulator.reg_write(UC_X86_REG_ESP, stack)
        probe.trace = []
        emulator.emu_start(0x6F3AD0, 0x10000000, count=100000)
        assert emulator.reg_read(UC_X86_REG_ESP) == stack+24, probe.trace[-10:]
        actual = struct.unpack('<iii', emulator.mem_read(output, 12))
        expected = muzzle_coords(position, flh, angle, draw_matrix=flat_draw_matrix(body_angle),
            body_angle=body_angle, turret_offset=turret_offset, burst_index=burst)
        case = dict(method=hex(method), position=position, flh=flh,
            body_angle=body_angle, weapon_angle=angle, turret_offset=turret_offset,
            burst_index=burst, actual=actual, expected=expected)
        assert actual == expected, case
        locomotor_cases.append(case)
    timer_cases = []
    probe.write(unit+0x674, '<I', 0)
    probe.write(unit_type+0x720, '<i', 0)
    probe.write(weapon+4, '<iii', 0, 50, 0)
    probe.write(direction, '<I', 16384)
    for burst, (start, duration, paused_remaining, frame) in itertools.product(
            range(6), ((-1, 5, 0, 100), (90, 5, 0, 95), (90, 5, 0, 96),
                       (90, 5, 0, 97), (90, 0, 0, 100), (90, 0, 5, 100),
                       (2147483640, 5, 0, -2147483648), (-20, 5, 0, 0))):
        probe.write(unit+0x3B8, '<i', burst)
        probe.write(unit+0x2EC, '<i', start)
        probe.write(unit+0x2F4, '<ii', duration, paused_remaining)
        probe.write(0xA8ED84, '<i', frame)
        probe.write(stack, '<IIIiii', 0x10000000, output, 0, 0, 0, 0)
        emulator.reg_write(UC_X86_REG_ECX, unit)
        emulator.reg_write(UC_X86_REG_ESP, stack)
        emulator.emu_start(0x6F3AD0, 0x10000000, count=100000)
        actual_burst = struct.unpack('<i', emulator.mem_read(unit+0x3B8, 4))[0]
        expected_burst = effective_flh_burst(burst, frame, start, duration, paused_remaining)
        actual = struct.unpack('<iii', emulator.mem_read(output, 12))
        expected = muzzle_coords(position, (0, 50, 0), 16384, burst_index=expected_burst)
        case = dict(burst_index=burst, frame=frame, rearm_start=start, rearm_duration=duration,
                    paused_remaining=paused_remaining, actual_burst=actual_burst,
                    expected_burst=expected_burst, actual=actual, expected=expected)
        assert actual_burst == expected_burst and actual == expected, case
        timer_cases.append(case)
    pe = pefile.PE(data=probe.raw)
    decoder = Cs(CS_ARCH_X86, CS_MODE_32)
    instructions = {}
    for name, address, length in (
            ('get_flh', 0x6F3AD0, 0x28D), ('slot_patch', 0xC2D51F, 0x3F),
            ('burst_patch', 0xC2D17D, 0x41), ('burst_alternate_patch', 0xC2D560, 0x1D),
            ('translate', 0x5AE890, 0x5F), ('rotate_z', 0x5AF1A0, 0x9C),
            ('walk_draw_matrix', 0x55A730, 0x9F), ('drive_draw_matrix', 0x4AFF60, 0x4A5),
            ('turret_offset_ini', 0x715876, 0x24),
            ('alternate_flh_ini', 0x71374C, 0x1A),
            ('standard_flh_ini', 0x715D94, 0xBE),
            ('elite_flh_ini', 0x715E94, 0xC2)):
        instructions[name] = [dict(address=hex(i.address), bytes=i.bytes.hex(),
                                  instruction=i.mnemonic+' '+i.op_str)
            for i in decoder.disasm(pe.get_data(address-0x400000, length), address)]
    output_path = ROOT/'zizouqi/evidence/engine/flh-probe.json'
    output_path.write_text(json.dumps(dict(sha256=hashlib.sha256(probe.raw).hexdigest(),
        scope='Full GetFLH normal slot with UseAlternateFLH=false; '
              'type, weapon slot, facing, render coords and locomotor matrix queries injected; '
              'additional cases execute original Walk and flat, untilted Drive matrix generation; '
              'ramps, rocking, other locomotors and other caller paths not verified',
        fpu_control_word='0xE7F', instructions=instructions, cases=cases,
        locomotor_cases=locomotor_cases, timer_cases=timer_cases),
        indent=2)+'\n', encoding='utf-8')
    print(f'{len(cases)} current-EXE FLH matrix cases matched')
    print(f'{len(locomotor_cases)} current-EXE walking/flat driving FLH cases matched')
    print(f'{len(timer_cases)} current-EXE FLH rearm/burst reset cases matched')


if __name__ == '__main__':
    main()
