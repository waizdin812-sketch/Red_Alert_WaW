"""Compare weapon speed calculation and sqrt table to the actual current PE."""
import hashlib
import json
import math
import struct
import pefile
from capstone import Cs, CS_ARCH_X86, CS_MODE_32
from unicorn.x86_const import UC_X86_REG_EAX, UC_X86_REG_ECX, UC_X86_REG_ESP, UC_X86_REG_FPCW
from unicorn import UC_HOOK_CODE
from .damage_probe import DamageProbe
from zizouqi.assets import ROOT
from zizouqi.ballistics import calculate_speed


def main():
    probe = DamageProbe(ROOT/'gamemd.exe')
    emulator = probe.emulator
    emulator.reg_write(UC_X86_REG_FPCW, 0xE7F)
    observed = {}
    def observe(emulator, address, size, user_data):
        if address == 0x4CAC40:
            stack = emulator.reg_read(UC_X86_REG_ESP)
            observed['sqrt_input'] = struct.unpack('<d', emulator.mem_read(stack+4, 8))[0]
            observed['control_word'] = hex(emulator.reg_read(UC_X86_REG_FPCW))
        elif address == 0x4CAC71:
            stack = emulator.reg_read(UC_X86_REG_ESP)
            observed['float32_input'] = struct.unpack('<f', emulator.mem_read(stack+4, 4))[0]
    emulator.hook_add(UC_HOOK_CODE, observe)
    pe = pefile.PE(data=probe.raw)
    base = pe.OPTIONAL_HEADER.ImageBase
    table_bytes = pe.get_data(0x8650BC-base, 16384*4)
    table = struct.unpack('<16384I', table_bytes)
    for index, value in enumerate(table):
        normalized = (1+(index & 8191)/8192)*(2 if index >= 8192 else 1)
        assert value == int((math.sqrt(normalized)-1)*8388608), index
    weapon, projectile = 0x20005000, 0x20006000
    cases = []
    firing_cases = []
    for speed in (0, 1, 40, 100, 200):
        for distance in (0, 1, 256, 1472, 1536, 2048, 4096):
            for gravity in (0, 1, 6, 10, -6):
                for rot in (0, 1, -1):
                    for floater in (False, True):
                        for has_projectile in (False, True):
                            probe.write(0x20001000+0x16B8, '<i', gravity)
                            probe.write(weapon+0xA0, '<I', projectile if has_projectile else 0)
                            probe.write(weapon+0xA8, '<i', speed)
                            probe.write(weapon+0xB4, '<i', distance)
                            probe.write(projectile+0x2DC, '<i', rot)
                            probe.write(projectile+0x295, '<B', floater)
                            probe.write(0x30010000, '<I', 0x10000000)
                            emulator.reg_write(UC_X86_REG_ECX, weapon)
                            emulator.reg_write(UC_X86_REG_ESP, 0x30010000)
                            probe.trace = []
                            emulator.emu_start(0x7729F0, 0x10000000, timeout=1000000, count=10000)
                            assert probe.trace[-1] == '0x772a4c'
                            actual = struct.unpack('<i', emulator.mem_read(weapon+0xA8, 4))[0]
                            expected = calculate_speed(speed, distance, gravity, rot, floater, has_projectile)
                            case = dict(speed=speed, range_leptons=distance, gravity=gravity,
                                projectile_rot=rot, floater=floater, has_projectile=has_projectile,
                                actual=actual, expected=expected)
                            assert actual == expected, dict(case, **observed)
                            cases.append(case)
                            probe.write(weapon+0xA8, '<i', speed)
                            probe.write(0x30010000, '<Ii', 0x10000000, distance)
                            emulator.reg_write(UC_X86_REG_ECX, weapon)
                            emulator.reg_write(UC_X86_REG_ESP, 0x30010000)
                            emulator.emu_start(0x773070, 0x10000000, timeout=1000000, count=10000)
                            firing_actual = emulator.reg_read(UC_X86_REG_EAX)
                            if firing_actual >= 2**31:
                                firing_actual -= 2**32
                            assert firing_actual == expected, dict(case, firing_actual=firing_actual)
                            firing_cases.append(dict(case, actual=firing_actual))
    decoder = Cs(CS_ARCH_X86, CS_MODE_32)
    instructions = {}
    for name, address, length in (
        ('weapon_calculate_speed', 0x7729F0, 0x5D),
        ('firing_speed_for_target_distance', 0x773070, 0x5A),
        ('fireat_horizontal_distance_and_speed', 0x6FE4F6, 0x49),
        ('range_gravity_speed', 0x48AB90, 0x27),
        ('floater_gravity', 0x48ACF0, 0x12),
        ('table_sqrt', 0x4CAC40, 0x6E),
        ('default_gravity', 0x6674D6, 0xA),
        ('audiovisual_gravity_read', 0x66B3D1, 0x13),
        ('default_weapon_speed', 0x771CA3, 0x6),
        ('integer_conversion_sets_control_word', 0x7C5F00, 0x3D)):
        instructions[name] = [dict(address=hex(i.address), bytes=i.bytes.hex(),
            instruction=i.mnemonic+' '+i.op_str) for i in decoder.disasm(
                pe.get_data(address-base, length), address)]
    output = ROOT/'zizouqi/evidence/engine/projectile-speed-probe.json'
    output.write_text(json.dumps(dict(sha256=hashlib.sha256(probe.raw).hexdigest(),
        scope='Full weapon CalculateSpeed and called arithmetic in synthetic memory; '
              'not launch velocity, trajectory AI, steering, collision or detonation timing',
        fpu_control_word='0xE7F (also left active by current EXE integer conversion helper)',
        sqrt_table=dict(address='0x8650BC', entries=16384,
                        sha256=hashlib.sha256(table_bytes).hexdigest()),
        instructions=instructions, cases=cases, firing_cases=firing_cases), indent=2)+'\n', encoding='utf-8')
    print(f'{len(cases)} current-EXE weapon speed calls, {len(firing_cases)} firing speed calls '
          'and 16384 sqrt table entries matched')


if __name__ == '__main__':
    main()
