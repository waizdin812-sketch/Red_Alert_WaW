"""Verify actual BulletData initialization and stateful Arm checks in PE."""
import hashlib
import json
import struct

import pefile
from capstone import Cs, CS_ARCH_X86, CS_MODE_32
from unicorn.x86_const import UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_ESP

from .damage_probe import DamageProbe
from zizouqi.assets import ROOT
from zizouqi.fuse import ProjectileFuse


def main():
    probe = DamageProbe(ROOT/'gamemd.exe')
    emulator = probe.emulator
    data, source_ptr, target_ptr, stack = 0x20005000, 0x20006000, 0x20007000, 0x30010000
    cases, launches, selections = [], [], []
    source, target = (1024, 1536, 128), (2048, 1536, 0)
    for arm_frames in (0, 1, 5, 20):
        for lifetime in (0, 10, 30):
            frame = 100
            probe.write(0xA8ED84, '<i', frame)
            probe.write(source_ptr, '<iii', *source)
            probe.write(target_ptr, '<iii', *target)
            probe.write(stack, '<IIIii', 0x10000000, source_ptr, target_ptr, arm_frames, lifetime)
            emulator.reg_write(UC_X86_REG_ECX, data)
            emulator.reg_write(UC_X86_REG_ESP, stack)
            emulator.emu_start(0x4E1130, 0x10000000, timeout=1000000, count=10000)
            fuse = ProjectileFuse.launch(source, target, frame, arm_frames, lifetime)
            assert struct.unpack('<i', emulator.mem_read(data, 4))[0] == fuse.start_frame
            assert struct.unpack('<i', emulator.mem_read(data+8, 4))[0] == fuse.lifetime_frames
            assert struct.unpack('<i', emulator.mem_read(data+0xC, 4))[0] == fuse.start_frame
            assert struct.unpack('<i', emulator.mem_read(data+0x14, 4))[0] == fuse.arm_frames
            assert struct.unpack('<iii', emulator.mem_read(data+0x18, 12)) == fuse.target
            assert struct.unpack('<i', emulator.mem_read(data+0x24, 4))[0] == fuse.previous_distance
            launches.append(dict(source=source, target=target, frame=frame,
                                 arm_frames=arm_frames, lifetime_frames=lifetime, previous_distance=fuse.previous_distance))
            for elapsed, dx in enumerate((1024, 768, 512, 256, 129, 128, 127, 66, 65, 64,
                                          63, 0, -63, -64, -65, -128, -256, -512, -768)):
                position = (target[0]-dx, target[1], target[2])
                probe.write(0xA8ED84, '<i', frame+elapsed)
                probe.write(source_ptr, '<iii', *position)
                probe.write(stack, '<II', 0x10000000, source_ptr)
                emulator.reg_write(UC_X86_REG_ECX, data)
                emulator.reg_write(UC_X86_REG_ESP, stack)
                emulator.emu_start(0x4E11F0, 0x10000000, timeout=1000000, count=10000)
                actual = emulator.reg_read(UC_X86_REG_EAX)
                previous = fuse.previous_distance
                expected = fuse.check(position, frame+elapsed)
                actual_previous = struct.unpack('<i', emulator.mem_read(data+0x24, 4))[0]
                case = dict(frame=frame+elapsed, arm_frames=arm_frames, position=position,
                    target=target, previous_distance=previous, actual=actual, expected=expected,
                    actual_previous_distance=actual_previous, expected_previous_distance=fuse.previous_distance)
                assert actual == expected and actual_previous == fuse.previous_distance, case
                cases.append(case)
    # Paused and signed-counter boundary fixtures, independent of constructor.
    for start in (-1, 0, 100, 2147483640):
        for now in (-2147483640, 0, 99, 100, 101, 120):
            for arm in (0, 1, 20):
                fuse = ProjectileFuse(start, arm, arm, target, 1000)
                probe.write(data+0xC, '<i', start)
                probe.write(data+0x14, '<i', arm)
                probe.write(data+0x18, '<iii', *target)
                probe.write(data+0x24, '<i', 1000)
                probe.write(source_ptr, '<iii', *target)
                probe.write(0xA8ED84, '<i', now)
                probe.write(stack, '<II', 0x10000000, source_ptr)
                emulator.reg_write(UC_X86_REG_ECX, data)
                emulator.reg_write(UC_X86_REG_ESP, stack)
                emulator.emu_start(0x4E11F0, 0x10000000, timeout=1000000, count=10000)
                actual = emulator.reg_read(UC_X86_REG_EAX)
                expected = fuse.check(target, now)
                assert actual == expected, (start, now, arm, actual, expected)
                cases.append(dict(start=start, frame=now, arm_frames=arm, actual=actual, expected=expected))
    bullet, projectile, abstract, vtable = 0x20008000, 0x20009000, 0x2000A000, 0x2000B000
    probe.write(bullet+0xAC, '<I', projectile)
    probe.write(bullet+0x9C, '<iii', *source)
    probe.write(abstract, '<I', vtable)
    probe.write(vtable+0x2C, '<I', 0x10000100)
    emulator.mem_write(0x10000100, b'\xa1'+struct.pack('<I', 0x2000C000)+b'\xc3')
    for kind in (None, 2, 15, 40):
        for arm in (0, 5, 20):
            probe.write(projectile+0x2F0, '<i', arm)
            probe.write(bullet+0x10C, '<I', abstract if kind is not None else 0)
            probe.write(0x2000C000, '<i', kind or 0)
            probe.write(0xA8ED84, '<i', 100)
            probe.write(stack+0x44, '<iii', *target)
            emulator.reg_write(UC_X86_REG_EBX, bullet)
            emulator.reg_write(UC_X86_REG_ESP, stack)
            emulator.emu_start(0x468A3F, 0x468A98, timeout=1000000, count=10000)
            selected = ProjectileFuse.for_projectile(source, target, 100, arm, kind == 2)
            actual_arm = struct.unpack('<i', emulator.mem_read(bullet+0xB8+0x14, 4))[0]
            actual_lifetime = struct.unpack('<i', emulator.mem_read(bullet+0xB8+8, 4))[0]
            actual_target = struct.unpack('<iii', emulator.mem_read(bullet+0xB8+0x18, 12))
            actual_previous = struct.unpack('<i', emulator.mem_read(bullet+0xB8+0x24, 4))[0]
            assert actual_arm == selected.arm_frames
            assert actual_lifetime == selected.lifetime_frames
            assert actual_target == selected.target
            assert actual_previous == selected.previous_distance
            selections.append(dict(target_type=kind, configured_arm=arm, actual_arm=actual_arm,
                actual_lifetime=actual_lifetime, actual_target=actual_target, actual_previous_distance=actual_previous))
    pe = pefile.PE(data=probe.raw)
    decoder = Cs(CS_ARCH_X86, CS_MODE_32)
    instructions = {}
    for name, address, length in (('initialize', 0x4E1130, 0xBA), ('arm_check', 0x4E11F0, 0xBB),
                                  ('moveto_arm_selection', 0x468A3F, 0x59),
                                  ('default_inviso_false', 0x46BBCE, 0x50),
                                  ('moveto_inviso_branch', 0x4688A9, 0x14),
                                  ('inviso_path_zero_speed', 0x46898C, 0xB3)):
        instructions[name] = [dict(address=hex(i.address), bytes=i.bytes.hex(),
                                  instruction=i.mnemonic+' '+i.op_str)
                             for i in decoder.disasm(pe.get_data(address-0x400000, length), address)]
    output = ROOT/'zizouqi/evidence/engine/fuse-probe.json'
    output.write_text(json.dumps(dict(sha256=hashlib.sha256(probe.raw).hexdigest(),
        scope='BulletData initialization, Arm check and MoveTo Arm selection; '
              'WhatAmI return is injected; excludes lifetime expiry callers and full Bullet AI',
        fpu_control_word='0xE7F', instructions=instructions, launches=launches,
        selections=selections, cases=cases), indent=2)+'\n', encoding='utf-8')
    print(f'{len(launches)} current-EXE fuse initializations, {len(cases)} Arm checks '
          f'and {len(selections)} MoveTo selections matched')


if __name__ == '__main__':
    main()
