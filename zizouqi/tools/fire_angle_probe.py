"""Execute Unit GetFireError's actual facing gate with explicit direction input."""
import hashlib
import json
import struct
import pefile
from capstone import Cs, CS_ARCH_X86, CS_MODE_32
from unicorn.x86_const import (UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ESI,
                              UC_X86_REG_EBP, UC_X86_REG_EIP, UC_X86_REG_ESP)
from .damage_probe import DamageProbe
from zizouqi.assets import ROOT
from zizouqi.facing import can_fire_angle


class FireAngleProbe(DamageProbe):
    def _instruction(self, emulator, address, size, user_data):
        super()._instruction(emulator, address, size, user_data)
        if address == 0x5F3DB0:
            stack = emulator.reg_read(UC_X86_REG_ESP)
            ret, output, target = struct.unpack('<III', emulator.mem_read(stack, 12))
            self.write(output, '<I', self.target_angle)
            emulator.reg_write(UC_X86_REG_EAX, output)
            emulator.reg_write(UC_X86_REG_ESP, stack+12)
            emulator.reg_write(UC_X86_REG_EIP, ret)
        elif address == 0x741300:
            self.allowed = True
            emulator.emu_stop()

    def run_gate(self, current, target, projectile_rot, turret, omni, visceroid):
        unit, weapon, unit_type, projectile = 0x20006000, 0x20007000, 0x20008000, 0x2000A000
        self.emulator.mem_write(unit, bytes(0x1000))
        self.emulator.mem_write(weapon, bytes(0x1000))
        self.emulator.mem_write(unit_type, bytes(0x1000))
        self.write(unit+0x6C4, '<I', unit_type)
        self.write(unit+0x388, '<I', current if not turret else (current+8192)%65536)
        self.write(unit+0x3A0, '<I', current if turret else (current+8192)%65536)
        self.write(unit_type+0xCA1, '<B', turret)
        self.write(unit_type+0xE18, '<B', visceroid == 1)
        self.write(unit_type+0xE19, '<B', visceroid == 2)
        self.write(weapon+0x12B, '<B', omni)
        self.write(weapon+0xA0, '<I', projectile)
        self.write(projectile+0x2DC, '<i', projectile_rot)
        self.write(0x30010000, '<11I', 0, 0, 0, 0, 0, 0, 0, 0x10000000, 0, 0, 0)
        emulator = self.emulator
        for register, value in ((UC_X86_REG_ESP, 0x30010000), (UC_X86_REG_ESI, unit),
                                (UC_X86_REG_EBX, weapon), (UC_X86_REG_EBP, 0x2000B000)):
            emulator.reg_write(register, value)
        self.target_angle = target
        self.allowed = False
        self.trace = []
        emulator.emu_start(0x74125C, 0x10000000, timeout=1000000, count=10000)
        assert self.allowed or emulator.reg_read(UC_X86_REG_EAX) == 2
        return self.allowed


def main():
    probe = FireAngleProbe(ROOT/'gamemd.exe')
    cases = []
    for turret in (False, True):
        for omni in (False, True):
            for visceroid in (0, 1, 2):
                for rot in (0, 1, -1, 10):
                    for target in (0, 65500):
                        for delta in (-32768, -4097, -4096, -2049, -2048, 0, 2048, 2049, 4096, 4097):
                            current = (target+delta) % 65536
                            actual = probe.run_gate(current, target, rot, turret, omni, visceroid)
                            weapon = dict(projectile_rot=rot, omni_fire=omni, visceroid=bool(visceroid))
                            expected = can_fire_angle(current, target, weapon)
                            assert actual == expected, (current, target, weapon, actual, expected)
                            cases.append(dict(current=current, target=target, turret=turret,
                                weapon=weapon, visceroid_type=visceroid, result=actual))
    pe = pefile.PE(data=probe.raw)
    base = pe.OPTIONAL_HEADER.ImageBase
    assert pe.get_data(0x81B164-base, 4) == b'ROT\0'
    decoder = Cs(CS_ARCH_X86, CS_MODE_32)
    instructions = {}
    for name, address, length in (
        ('unit_angle_gate', 0x74125C, 0xA4),
        ('weapon_omni_fire_read', 0x7726FB, 0x22),
        ('unit_visceroid_flags_read', 0x74786F, 0x2D),
        ('projectile_rot_read', 0x46BF27, 0x1A),
        ('type_default_rot', 0x71121C, 0x6)):
        instructions[name] = [dict(address=hex(i.address), bytes=i.bytes.hex(),
            instruction=i.mnemonic+' '+i.op_str) for i in decoder.disasm(
                pe.get_data(address-base, length), address)]
    (ROOT/'zizouqi/evidence/engine/fire-angle-probe.json').write_text(json.dumps(dict(
        sha256=hashlib.sha256(probe.raw).hexdigest(),
        scope='Unit facing gate at 0x74125C only; target-angle helper return injected; '
              'not the complete GetFireError or target-coordinate conversion',
        instructions=instructions, cases=cases),
        indent=2)+'\n', encoding='utf-8')
    print(f'{len(cases)} current-EXE firing-angle gates matched')


if __name__ == '__main__':
    main()
