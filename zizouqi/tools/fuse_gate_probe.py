"""Verify original Bullet AI Arm caller and detonation/snap eligibility."""
import hashlib
import itertools
import json
import struct

import pefile
from capstone import Cs, CS_ARCH_X86, CS_MODE_32
from unicorn import UC_HOOK_CODE
from unicorn.x86_const import UC_X86_REG_EAX, UC_X86_REG_EBP, UC_X86_REG_EIP, UC_X86_REG_ESI, UC_X86_REG_ESP

from .damage_probe import DamageProbe
from zizouqi.assets import ROOT
from zizouqi.fuse import projectile_fuse_gate
from zizouqi.weapons import degenerate_damage


def main():
    probe = DamageProbe(ROOT/'gamemd.exe')
    emulator, stack = probe.emulator, 0x30010000
    bullet, projectile, owner, vtable, owner_type = (
        0x20005000, 0x20006000, 0x20007000, 0x20008000, 0x20009000)
    probe.write(bullet+0xAC, '<I', projectile)
    probe.write(owner, '<I', vtable)
    probe.write(vtable+0x84, '<I', 0x10000100)
    emulator.mem_write(0x10000100, b'\xb8'+struct.pack('<I', owner_type)+b'\xc3')
    result, injected = {}, {}

    def observe(uc, address, size, user_data):
        if address == 0x4E11F0:
            injected['calls'] += 1
            call_stack = uc.reg_read(UC_X86_REG_ESP)
            return_address = struct.unpack('<I', uc.mem_read(call_stack, 4))[0]
            uc.reg_write(UC_X86_REG_EAX, injected['state'])
            uc.reg_write(UC_X86_REG_ESP, call_stack+8)
            uc.reg_write(UC_X86_REG_EIP, return_address)
        elif address in (0x467CCA, 0x467E53, 0x467FBA):
            result['exit'] = address
            uc.emu_stop()

    emulator.hook_add(UC_HOOK_CODE, observe)
    cases = []
    for rot, ranged, dropping, state, jumpjet, contact, target, cell in itertools.product(
            (-1, 0, 40), (False, True), (False, True), (0, 1, 2),
            (None, False, True), (False, True), (False, True), (False, True)):
        probe.write(projectile+0x2DC, '<i', rot)
        probe.write(projectile+0x2A0, '<B', ranged)
        probe.write(projectile+0x29C, '<B', dropping)
        probe.write(projectile+0x2A6, '<B', 0)  # Degenerates is a separate path.
        probe.write(bullet+0xB0, '<I', owner if jumpjet is not None else 0)
        probe.write(owner_type+0xD94, '<B', bool(jumpjet))
        probe.write(bullet+0x10C, '<I', 0x2000A000 if target else 0)
        probe.write(stack+0x18, '<B', contact)
        probe.write(stack+0x1F, '<B', cell)
        probe.write(stack+0x60, '<i', -999)
        emulator.reg_write(UC_X86_REG_EBP, bullet)
        emulator.reg_write(UC_X86_REG_ESI, 0xDEADBEEF)
        emulator.reg_write(UC_X86_REG_ESP, stack)
        injected.update(state=state, calls=0)
        result.clear()
        probe.trace = []
        emulator.emu_start(0x467C0C, 0x10000000, count=10000)
        assert 'exit' in result, probe.trace
        actual_state = struct.unpack('<i', emulator.mem_read(stack+0x60, 4))[0]
        actual = (actual_state, result['exit'] != 0x467FBA, result['exit'] == 0x467CCA)
        expected = projectile_fuse_gate(state, rot, ranged, dropping, bool(jumpjet), contact, target, cell)
        case = dict(rot=rot, ranged=ranged, dropping=dropping, injected_arm_state=state,
                    owner_jumpjet=jumpjet, contact=contact, has_target=target, cell_contact=cell,
                    arm_calls=injected['calls'], exit=hex(result['exit']), actual=actual, expected=expected)
        assert injected['calls'] == int(rot > 0 or ranged), case
        assert actual == expected, case
        cases.append(case)
    decay_cases = []
    probe.write(projectile+0x2DC, '<i', 0)
    probe.write(projectile+0x2A0, '<B', 0)
    probe.write(projectile+0x29C, '<B', 0)
    probe.write(projectile+0x2A6, '<B', 1)
    probe.write(bullet+0xB0, '<I', 0)
    probe.write(stack+0x18, '<B', 0)
    for damage, amount, limit in itertools.product(
            (-2147483648, -100, 0, 4, 5, 6, 10, 100, 2147483647),
            (-1, 0, 1, 10, 2147483647), (-10, 0, 5, 50, 2147483647)):
        probe.write(bullet+0x6C, '<i', damage)
        probe.write(projectile+0x2FC, '<i', amount)
        probe.write(projectile+0x300, '<i', limit)
        emulator.reg_write(UC_X86_REG_EBP, bullet)
        emulator.reg_write(UC_X86_REG_ESP, stack)
        result.clear()
        emulator.emu_start(0x467C0C, 0x10000000, count=10000)
        assert result.get('exit') == 0x467FBA, result
        actual = struct.unpack('<i', emulator.mem_read(bullet+0x6C, 4))[0]
        expected = degenerate_damage(damage, amount, limit)
        case = dict(damage=damage, amount=amount, limit=limit, actual=actual, expected=expected)
        assert actual == expected, case
        decay_cases.append(case)
    pe = pefile.PE(data=probe.raw)
    ini_fields = []
    for name, address, field in (
            ('Ranged', 0x81B0B8, 'BulletType+0x2A0'),
            ('Dropping', 0x81B0DC, 'BulletType+0x29C'),
            ('JumpJet', 0x843640, 'TechnoType+0xD94'),
            ('Degenerates', 0x81B08C, 'BulletType+0x2A6'),
            ('DegenerateAmount', 0xBA51C1, 'BulletType+0x2FC'),
            ('DegenerateLimit', 0xBA51D4, 'BulletType+0x300')):
        actual_name = pe.get_string_at_rva(address-0x400000).decode('ascii')
        assert actual_name == name, (name, actual_name)
        ini_fields.append(dict(name=name, address=hex(address), field=field))
    decoder = Cs(CS_ARCH_X86, CS_MODE_32)
    instructions = {}
    for name, address, length in (('gate', 0x467C0C, 0xBE),
                                  ('ranged_ini', 0x46C0CE, 0x1A),
                                  ('dropping_ini', 0x46C060, 0x20),
                                  ('jumpjet_ini', 0x7151E5, 0x21),
                                  ('degeneration', 0xC2FAF0, 0x40),
                                  ('degeneration_ini', 0xC31700, 0x34),
                                  ('degeneration_defaults', 0xC31B00, 0x1B)):
        instructions[name] = [dict(address=hex(i.address), bytes=i.bytes.hex(),
                                  instruction=i.mnemonic+' '+i.op_str)
                             for i in decoder.disasm(pe.get_data(address-0x400000, length), address)]
    output = ROOT/'zizouqi/evidence/engine/fuse-gate-probe.json'
    output.write_text(json.dumps(dict(sha256=hashlib.sha256(probe.raw).hexdigest(),
        scope='Arm caller, JumpJet state correction and detonation/snap eligibility; '
              'Arm return and collision flags injected; separate Degenerates cases; '
              'excludes subsequent Airburst/Proximity, distance and damage checks',
        ini_fields=ini_fields, instructions=instructions, cases=cases,
        decay_cases=decay_cases), indent=2)+'\n', encoding='utf-8')
    print(f'{len(cases)} current-EXE fuse caller/detonation gate cases matched')
    print(f'{len(decay_cases)} current-EXE projectile damage degeneration cases matched')


if __name__ == '__main__':
    main()
