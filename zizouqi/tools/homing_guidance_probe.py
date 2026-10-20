"""Record connected original homing speed, steering and proximity blocks."""
import hashlib
import json
import math
import struct

import pefile
from capstone import Cs, CS_ARCH_X86, CS_MODE_32
from unicorn import UC_HOOK_CODE, UC_HOOK_MEM_WRITE
from unicorn.x86_const import UC_X86_REG_EAX, UC_X86_REG_EBP, UC_X86_REG_EIP, UC_X86_REG_ESP, UC_X86_REG_ECX, UC_X86_REG_EDX

from .damage_probe import DamageProbe
from zizouqi.assets import ROOT
from zizouqi.homing import HomingSpeed, homing_turn_rate, homing_guidance, homing_proximity
from zizouqi.homing import HomingApproach, homing_approach_gain, homing_safety_contact
from zizouqi.flight import HomingFlight
from zizouqi.fuse import ProjectileFuse


def main():
    probe = DamageProbe(ROOT/'gamemd.exe')
    uc, stack = probe.emulator, 0x30010000
    bullet, projectile, target, vtable, coords, cell = (
        0x20005000, 0x20006000, 0x20007000, 0x20008000, 0x20009000, 0x2000A000)
    probe.write(bullet, '<II', vtable, vtable)
    probe.write(bullet+0xAC, '<I', projectile)
    probe.write(bullet+0x10C, '<I', target)
    probe.write(target, '<I', vtable)
    probe.write(target+0x14, '<I', 0)
    for slot, stub in ((0x10, 0x10000100), (0x48, 0x10000110),
                       (0x58, 0x10000120), (0x2C, 0x10000130), (0x1C8, 0x10000140)):
        probe.write(vtable+slot, '<I', stub)
    uc.mem_write(0x10000100, b'\xb8'+struct.pack('<I', 123)+b'\xc2\x04\x00')
    uc.mem_write(0x10000110, b'\xb8'+struct.pack('<I', bullet+0x9C)+b'\xc2\x04\x00')
    uc.mem_write(0x10000120, b'\xb8'+struct.pack('<I', coords)+b'\xc2\x04\x00')
    uc.mem_write(0x10000130, b'\xb8'+struct.pack('<I', 6)+b'\xc3')
    uc.mem_write(0x10000140, b'\xa1'+struct.pack('<I', bullet+0xA4)+b'\xc3')
    probe.write(0x20001000+0x598, '<d', .3)
    probe.write(0xABEF44, '<i', 0)
    probe.write(0xABEF50, '<i', 104)
    probe.write(cell+0x140, '<I', 0)
    calls = []
    stages = []
    writes = []

    def observe(uc, address, size, user_data):
        if address in (0x466B0C, 0x466D31, 0x466D36):
            stages.append(dict(address=hex(address),
                velocity=struct.unpack('<ddd', uc.mem_read(bullet+0xE8, 24)),
                pending_velocity=struct.unpack('<ddd', uc.mem_read(stack+0x90, 24)),
                position=struct.unpack('<iii', uc.mem_read(stack+0x24, 12))))
        if address == 0x5B20F0:
            calls.append('guidance')
            stages.append(dict(address=hex(address), ecx=hex(uc.reg_read(UC_X86_REG_ECX)),
                               edx=hex(uc.reg_read(UC_X86_REG_EDX)), esp=hex(uc.reg_read(UC_X86_REG_ESP))))
        if address in (0x565730, 0x578080):
            calls.append(hex(address))
            call_stack = uc.reg_read(UC_X86_REG_ESP)
            return_address = struct.unpack('<I', uc.mem_read(call_stack, 4))[0]
            uc.reg_write(UC_X86_REG_EAX, cell if address == 0x565730 else 0)
            uc.reg_write(UC_X86_REG_ESP, call_stack+8)
            uc.reg_write(UC_X86_REG_EIP, return_address)

    uc.hook_add(UC_HOOK_CODE, observe)
    def observe_write(uc, access, address, size, value, user_data):
        if stack+0x90 <= address < stack+0xA8:
            writes.append(dict(instruction=hex(uc.reg_read(UC_X86_REG_EIP)),
                               address=hex(address), size=size, value=value))
    uc.hook_add(UC_HOOK_MEM_WRITE, observe_write)
    trajectories = []
    for heading in range(8):
        for lock_duration in (0, 8):
            source, aim = (2048, 2048, 100), (4096, 2048, 0)
            velocity = (math.sin(heading*math.pi/4), -math.cos(heading*math.pi/4), 0.)
            port_speed = HomingSpeed()
            port_approach = HomingApproach()
            weapon = dict(projectile_rot=20, acceleration=3, course_lock_duration=lock_duration,
                          missile_rot_variation=.3, missile_safety_altitude=750)
            runtime = HomingFlight(source, velocity, aim,
                ProjectileFuse.for_projectile(source, aim, 100, 200), 30, 40, 123, aim)
            probe.write(bullet+0x9C, '<iii', *source)
            probe.write(bullet+0xE8, '<ddd', *velocity)
            probe.write(bullet+0x105, '<B', 1)
            probe.write(bullet+0x108, '<i', 0)
            probe.write(bullet+0x110, '<i', 40)
            probe.write(bullet+0x118, '<i', 0)
            probe.write(bullet+0x120, '<d', 0.)
            probe.write(projectile+0x2D0, '<i', 3)
            probe.write(projectile+0x2E0, '<i', lock_duration)
            probe.write(projectile+0x2DC, '<i', 20)
            for offset in (0x294, 0x299, 0x29D):
                probe.write(projectile+offset, '<B', 0)
            records = []
            for tick in range(30):
                if tick == 15:
                    aim = (4096, 3072, 0)
                probe.write(coords, '<iii', *aim)
                probe.write(stack+0x24, '<iii', *source)
                probe.write(stack+0x44, '<iii', *source)
                probe.write(stack+0x18, '<B', 0)
                probe.write(stack+0x20, '<i', 0)
                probe.write(0xA8ED84, '<i', 100+tick)
                uc.reg_write(UC_X86_REG_EBP, bullet)
                uc.reg_write(UC_X86_REG_ESP, stack)
                calls.clear()
                stages.clear()
                writes.clear()
                probe.trace = []
                accelerated = port_speed.update(velocity, 40, 3, lock_duration, 100+tick)
                turn = homing_turn_rate(20, .3, 100+tick, 123, source, aim)
                raw_turn = 0 if port_speed.course_locked else (turn & 255) << 8
                port_position, port_velocity, port_distance = homing_guidance(
                    source, accelerated, aim, raw_turn, lambda point: 0)
                port_final, port_contact = homing_proximity(
                    port_position, port_velocity, port_distance, source[2], aim)
                port_contact |= homing_safety_contact(aim, source[2], 750)
                gain = homing_approach_gain(source, port_final, aim)
                port_contact |= port_approach.update(gain, port_speed.course_locked)
                uc.emu_start(0x4668D9, 0x467B7A, count=100000)
                assert uc.reg_read(UC_X86_REG_ESP) == stack
                assert calls.count('guidance') == 1, calls
                position = struct.unpack('<iii', uc.mem_read(stack+0x24, 12))
                velocity = struct.unpack('<ddd', uc.mem_read(bullet+0xE8, 24))
                speed_stage = next(stage for stage in stages if stage['address'] == '0x466b0c')
                guidance_stage = next(stage for stage in stages if stage['address'] == '0x466d36')
                assert tuple(speed_stage['velocity']) == accelerated
                assert tuple(guidance_stage['position']) == port_position
                assert tuple(guidance_stage['pending_velocity']) == port_velocity
                assert velocity == port_velocity
                assert bool(uc.mem_read(bullet+0x105, 1)[0]) == port_speed.course_locked
                assert struct.unpack('<i', uc.mem_read(bullet+0x118, 4))[0] == port_approach.samples
                assert struct.unpack('<d', uc.mem_read(bullet+0x120, 8))[0] == port_approach.accumulated
                assert all(math.isfinite(v) for v in velocity)
                assert sum(v*v for v in velocity) < 10000, velocity
                contact = bool(uc.mem_read(stack+0x18, 1)[0])
                assert position == port_final
                assert contact == port_contact
                assert struct.unpack('<i', uc.mem_read(stack+0x20, 4))[0] == int(port_contact)
                runtime.advance(1/60, 100+tick, weapon, aim)
                assert (runtime.position, runtime.velocity, runtime.ended) == (position, velocity, contact)
                assert runtime.approach == port_approach
                records.append(dict(frame=100+tick, before=source, target=aim,
                    position=position, velocity=velocity, contact=contact,
                    lock=bool(uc.mem_read(bullet+0x105, 1)[0]), calls=list(calls)))
                records[-1]['stages'] = list(stages)
                records[-1]['port_guidance'] = dict(position=port_position, velocity=port_velocity,
                    distance=port_distance, raw_turn=raw_turn, accelerated=accelerated)
                if tick == 0:
                    records[-1]['writes'] = list(writes)
                # Explicit fixture writeback for the next frame; the real
                # later virtual location setter is outside this probe.
                source = position
                probe.write(bullet+0x9C, '<iii', *source)
                if contact:
                    break
            trajectories.append(dict(heading=heading, lock_duration=lock_duration, records=records))
    pe, decoder = pefile.PE(data=probe.raw), Cs(CS_ARCH_X86, CS_MODE_32)
    instructions = {}
    for label, address, length in (('caller', 0x4668D9, 0x592), ('guidance', 0x5B20F0, 0x833)):
        instructions[label] = [dict(address=hex(i.address), bytes=i.bytes.hex(),
                                    instruction=i.mnemonic+' '+i.op_str)
                               for i in decoder.disasm(pe.get_data(address-0x400000, length), address)]
    (ROOT/'zizouqi/evidence/engine/homing-guidance-probe.json').write_text(json.dumps(dict(
        sha256=hashlib.sha256(probe.raw).hexdigest(),
        scope='Original connected speed/course-lock, full guidance function and early proximity '
              'block, safety and progress accumulator through bridge gate; '
              'synthetic object ID, coordinate, object-kind and height virtual queries; '
              'map calls return empty flat cells; level-height fixture=104; later collision, '
              'Arm, location setter and detonation are not executed; composed speed/lock/turn/'
              'guidance/contact/target-snap port compared exactly at original stage boundaries',
        instructions=instructions, trajectories=trajectories), indent=2)+'\n', encoding='utf-8')
    print(f'{len(trajectories)} connected homing trajectories matched '
          f'({sum(len(t["records"]) for t in trajectories)} frames)')


if __name__ == '__main__':
    main()
