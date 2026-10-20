"""Verify Bullet AI target snap after caller has selected its snap branch."""
import hashlib
import json
import struct

import pefile
from capstone import Cs, CS_ARCH_X86, CS_MODE_32
from unicorn import UC_HOOK_CODE
from unicorn.x86_const import UC_X86_REG_EBP, UC_X86_REG_ECX, UC_X86_REG_ESP

from .damage_probe import DamageProbe
from zizouqi.assets import ROOT
from zizouqi.ballistics import target_snap


def main():
    probe = DamageProbe(ROOT/'gamemd.exe')
    emulator = probe.emulator
    bullet, projectile, target, vtable = 0x20005000, 0x20006000, 0x20007000, 0x20008000
    stack = 0x30010000
    probe.write(bullet+0xAC, '<I', projectile)
    probe.write(target, '<I', vtable)
    probe.write(vtable+0x58, '<I', 0x10000100)
    emulator.mem_write(0x10000100, b'\xb8'+struct.pack('<I', 0x20009000)+b'\xc2\x04\x00')
    stopped = []
    def observe(uc, address, size, user_data):
        if address == 0x467E37:
            stopped.append(address)
            uc.emu_stop()
    emulator.hook_add(UC_HOOK_CODE, observe)
    cases = []
    for dx in (-600, -385, -384, -130, -129, -128, -127, 0, 127, 128, 129, 130, 200, 201, 202, 384, 385, 600):
        for dz in (-300, 0, 300):
            for velocity in ((0., 0., 0.), (42., 0., 0.), (100., 0., 0.), (60., 80., .9)):
                for cell_contact in (False, True):
                    for arm_state in (0, 1):
                        for airburst, proximity in ((False, False), (True, False), (False, True)):
                            position, target_position = (1536+dx, 1536, 0), (1536, 1536, dz)
                            probe.write(stack+0x24, '<iii', *position)
                            probe.write(stack+0x1F, '<B', cell_contact)
                            probe.write(stack+0x60, '<i', arm_state)
                            probe.write(bullet+0xE8, '<ddd', *velocity)
                            probe.write(projectile+0x294, '<B', airburst)
                            probe.write(projectile+0x2A2, '<B', proximity)
                            probe.write(0x20009000, '<iii', *target_position)
                            emulator.reg_write(UC_X86_REG_EBP, bullet)
                            emulator.reg_write(UC_X86_REG_ECX, target)
                            emulator.reg_write(UC_X86_REG_ESP, stack)
                            stopped.clear()
                            probe.trace = []
                            emulator.emu_start(0x467CCA, 0x467E53, timeout=1000000, count=10000)
                            actual = bool(stopped)
                            expected = target_snap(position, target_position, velocity,
                                cell_contact, arm_state, airburst, proximity)
                            case = dict(position=position, target=target_position, velocity=velocity,
                                cell_contact=cell_contact, arm_state=arm_state, airburst=airburst,
                                proximity=proximity, actual=actual, expected=expected)
                            assert actual == expected, case
                            cases.append(case)
    pe = pefile.PE(data=probe.raw)
    decoder = Cs(CS_ARCH_X86, CS_MODE_32)
    instructions = [dict(address=hex(i.address), bytes=i.bytes.hex(),
                         instruction=i.mnemonic+' '+i.op_str)
                    for i in decoder.disasm(pe.get_data(0x467CCA-0x400000, 0x189), 0x467CCA)]
    output = ROOT/'zizouqi/evidence/engine/target-snap-probe.json'
    output.write_text(json.dumps(dict(sha256=hashlib.sha256(probe.raw).hexdigest(),
        scope='Snap decision block only; caller gates, virtual target coordinate query and '
              'Arm-state calculation are provided as explicit fixture inputs, not reconstructed',
        fpu_control_word='0xE7F', instructions=instructions, cases=cases), indent=2)+'\n', encoding='utf-8')
    print(f'{len(cases)} current-EXE target snap cases matched')


if __name__ == '__main__':
    main()
