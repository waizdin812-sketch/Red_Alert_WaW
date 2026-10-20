"""Verify nonvertical Bullet AI gravity and integer position construction."""
import hashlib
import json
import struct

import pefile
from capstone import Cs, CS_ARCH_X86, CS_MODE_32
from unicorn import UC_HOOK_CODE
from unicorn.x86_const import UC_X86_REG_EBP, UC_X86_REG_EIP, UC_X86_REG_ESP

from .damage_probe import DamageProbe
from zizouqi.assets import ROOT
from zizouqi.ballistics import ballistic_step


def main():
    probe = DamageProbe(ROOT/'gamemd.exe')
    emulator = probe.emulator
    bullet, projectile, stack = 0x20005000, 0x20006000, 0x30010000
    probe.write(bullet+0xAC, '<I', projectile)
    probe.write(projectile+0x2C0, '<B', 0)
    def next_block(uc, address, size, user_data):
        # Connect the same three verified blocks without starting a watchdog
        # thread for each segment. Map/collision code remains outside the probe.
        if address == 0x467494:
            uc.reg_write(UC_X86_REG_EIP, 0x4677A8)
        elif address == 0x4677D3:
            uc.reg_write(UC_X86_REG_EIP, 0x467A6A)
    emulator.hook_add(UC_HOOK_CODE, next_block)
    cases = []
    for position in ((0, 0, 0), (1536, 2048, 200), (-100, -200, -300)):
        for velocity in ((1., 2., 3.), (.9, -.9, 10.3), (70.5, 20.2, 35.9),
                         (-70.5, -20.2, -35.9), (0., 0., 0.)):
            for gravity in (0, 1, 3, 6, 10):
                for floater in (False, True):
                    current_position, current_velocity = position, velocity
                    for frame in range(10):
                        probe.write(0x20001000+0x16B8, '<i', gravity)
                        probe.write(projectile+0x295, '<B', floater)
                        probe.write(stack+0x24, '<iii', *current_position)
                        probe.write(stack+0x90, '<ddd', *current_velocity)
                        emulator.reg_write(UC_X86_REG_EBP, bullet)
                        emulator.reg_write(UC_X86_REG_ESP, stack)
                        probe.trace = []
                        emulator.emu_start(0x46718F, 0x467B1A, count=10000)
                        actual_position = struct.unpack('<iii', emulator.mem_read(stack+0x44, 12))
                        actual_velocity = struct.unpack('<ddd', emulator.mem_read(stack+0x90, 24))
                        written_position = struct.unpack('<iii', emulator.mem_read(stack+0x24, 12))
                        written_velocity = struct.unpack('<ddd', emulator.mem_read(bullet+0xE8, 24))
                        expected_position, expected_velocity = ballistic_step(
                            current_position, current_velocity, gravity*(.5 if floater else 1))
                        case = dict(frame=frame, position=current_position, velocity=current_velocity,
                            gravity=gravity, floater=floater, actual_position=actual_position,
                            actual_velocity=actual_velocity, expected_position=expected_position,
                            expected_velocity=expected_velocity, written_position=written_position,
                            written_velocity=written_velocity)
                        assert (actual_position, actual_velocity) == (expected_position, expected_velocity), case
                        assert written_position == expected_position and written_velocity == expected_velocity, case
                        cases.append(case)
                        current_position, current_velocity = actual_position, actual_velocity
    pe = pefile.PE(data=probe.raw)
    decoder = Cs(CS_ARCH_X86, CS_MODE_32)
    instructions = {}
    for name, address, length in (
            ('gravity_and_branch', 0x46718F, 0x51),
            ('vertical_ini_read', 0x46C344, 0x2F),
            ('gravity_position_integer_conversion', 0x467402, 0x92),
            ('position_writeback', 0x4677A8, 0x2B),
            ('velocity_writeback', 0x467A6A, 0xB0),
            ('vector_add', 0x46B960, 0x21)):
        instructions[name] = [dict(address=hex(i.address), bytes=i.bytes.hex(),
                                  instruction=i.mnemonic+' '+i.op_str)
                             for i in decoder.disasm(pe.get_data(address-0x400000, length), address)]
    output = ROOT/'zizouqi/evidence/engine/ballistic-step-probe.json'
    output.write_text(json.dumps(dict(sha256=hashlib.sha256(probe.raw).hexdigest(),
        scope='Vertical=no velocity/position calculation and writeback blocks; '
              'intervening map/collision/target checks are skipped using EIP hooks',
        fpu_control_word='0xE7F', instructions=instructions, cases=cases), indent=2)+'\n', encoding='utf-8')
    print(f'{len(cases)} current-EXE gravity/position steps matched')


if __name__ == '__main__':
    main()
