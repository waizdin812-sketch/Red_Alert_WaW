"""Connect original ordinary FireAt heading, speed, pitch and vector blocks."""
import hashlib
import itertools
import json
import struct

import pefile
from capstone import Cs, CS_ARCH_X86, CS_MODE_32
from unicorn import UC_HOOK_CODE
from unicorn.x86_const import (
    UC_X86_REG_EAX, UC_X86_REG_EBP, UC_X86_REG_EBX, UC_X86_REG_EDI,
    UC_X86_REG_EIP, UC_X86_REG_ESI, UC_X86_REG_ESP,
)

from .damage_probe import DamageProbe
from zizouqi.assets import ROOT
from zizouqi.ballistics import arcing_launch_velocity, engine_sqrt, launch_angle, _initial_speed


def main():
    probe = DamageProbe(ROOT/'gamemd.exe')
    emulator, stack = probe.emulator, 0x30010000
    weapon, projectile, firer, vtable, techno_type, bullet, frame = (
        0x20005000, 0x20006000, 0x20007000, 0x20008000, 0x20009000,
        0x2000A000, 0x2000B000)
    probe.write(weapon+0xA0, '<I', projectile)
    probe.write(bullet+0xAC, '<I', projectile)
    probe.write(firer, '<I', vtable)
    probe.write(vtable+0x84, '<I', 0x10000100)
    emulator.mem_write(0x10000100, b'\xb8'+struct.pack('<I', techno_type)+b'\xc3')
    probe.write(techno_type+0x6A4, '<i', 0)
    probe.write(projectile+0x2DC, '<i', 0)
    probe.write(projectile+0x2C0, '<B', 0)
    probe.write(projectile+0x29B, '<B', 1)
    selected = {}

    def observe(uc, address, size, user_data):
        if address == 0x6FEABF:
            # Ordinary shot: radial/random heading adjustments are not selected.
            uc.reg_write(UC_X86_REG_EIP, 0x6FEBEB)
        elif address == 0x70D590:
            call_stack = uc.reg_read(UC_X86_REG_ESP)
            return_address = struct.unpack('<I', uc.mem_read(call_stack, 4))[0]
            uc.reg_write(UC_X86_REG_EAX, int(selected['lobber']))
            uc.reg_write(UC_X86_REG_ESP, call_stack+8)
            uc.reg_write(UC_X86_REG_EIP, return_address)

    emulator.hook_add(UC_HOOK_CODE, observe)
    cases, indeterminate = [], []
    for speed, delta, gravity, floater, lobber in itertools.product(
            (20, 60, 102, 200),
            ((512, 0, 0), (768, 512, 0), (-1024, -512, -100),
             (128, 0, -100), (1, 0, 0), (0, 0, 100), (512, 0, 100)),
            (1, 6), (False, True), (False, True)):
        probe.write(stack+0x94, '<iii', *delta)
        probe.write(stack+0x28, '<i', speed)
        probe.write(stack+0x3C, '<I', bullet)
        probe.write(projectile+0x295, '<B', floater)
        probe.write(0x20001000+0x16B8, '<i', gravity)
        emulator.reg_write(UC_X86_REG_EAX, delta[1] & 0xFFFFFFFF)
        emulator.reg_write(UC_X86_REG_EBX, weapon)
        emulator.reg_write(UC_X86_REG_ESI, firer)
        emulator.reg_write(UC_X86_REG_EDI, delta[2] & 0xFFFFFFFF)
        emulator.reg_write(UC_X86_REG_EBP, frame)
        emulator.reg_write(UC_X86_REG_ESP, stack)
        selected['lobber'] = lobber
        probe.trace = []
        emulator.emu_start(0x6FE902, 0x6FF000, count=100000)
        assert probe.trace[-1] == '0x6feffc', probe.trace[-10:]
        actual_velocity = struct.unpack('<ddd', emulator.mem_read(stack+0x50, 24))
        success = bool(emulator.mem_read(stack+0x27, 1)[0])
        effective_gravity = gravity*(.5 if floater else 1)
        capped_speed = struct.unpack('<i', emulator.mem_read(stack+0x28, 4))[0]
        assert capped_speed == _initial_speed(speed, delta), (speed, delta, capped_speed)
        expected = arcing_launch_velocity(speed, delta, effective_gravity, lobber)
        case = dict(speed=speed, delta=delta, gravity=gravity, floater=floater,
                    lobber=lobber, capped_speed=capped_speed,
                    actual_velocity=actual_velocity, success=success, expected=expected)
        distance = int(engine_sqrt(delta[0]**2+delta[1]**2))
        if (not lobber and launch_angle(capped_speed, distance, delta[2], effective_gravity) is not None
                and launch_angle(capped_speed, distance+1, delta[2], effective_gravity) is None):
            indeterminate.append(case)
            continue
        assert success == (expected is not None), case
        if success:
            assert actual_velocity == expected, case
        cases.append(case)
    pe = pefile.PE(data=probe.raw)
    decoder = Cs(CS_ARCH_X86, CS_MODE_32)
    instructions = {}
    for name, address, length in (
            ('heading_and_initial_speed', 0x6FE902, 0x1BD),
            ('rotation_and_pitch_selection', 0x6FEBEB, 0x144),
            ('normalization_and_pitch', 0x6FEEB5, 0x14B)):
        instructions[name] = [dict(address=hex(i.address), bytes=i.bytes.hex(),
                                  instruction=i.mnemonic+' '+i.op_str)
                             for i in decoder.disasm(pe.get_data(address-0x400000, length), address)]
    output = ROOT/'zizouqi/evidence/engine/arcing-launch-probe.json'
    output.write_text(json.dumps(dict(sha256=hashlib.sha256(probe.raw).hexdigest(),
        scope='Connected ordinary arcing FireAt vector chain; radial adjustment skipped; '
              'aim delta, speed and lobber selector injected; excludes FLH and MoveTo',
        fpu_control_word='0xE7F', instructions=instructions, cases=cases,
        indeterminate_cases=indeterminate), indent=2)+'\n', encoding='utf-8')
    print(f'{len(cases)} current-EXE connected arcing launch cases matched; '
          f'{len(indeterminate)} indeterminate cases retained separately')


if __name__ == '__main__':
    main()
