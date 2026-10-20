"""Execute the continuous homing acceleration/course-lock stage in the PE."""
import hashlib
import itertools
import json
import struct

import pefile
from capstone import Cs, CS_ARCH_X86, CS_MODE_32
from unicorn.x86_const import UC_X86_REG_EBP, UC_X86_REG_ESP

from .damage_probe import DamageProbe
from zizouqi.assets import ROOT
from zizouqi.homing import HomingSpeed


def main():
    probe = DamageProbe(ROOT/'gamemd.exe')
    uc, stack, bullet, projectile = probe.emulator, 0x30010000, 0x20005000, 0x20006000
    probe.write(bullet+0xAC, '<I', projectile)
    cases = []

    def check(velocity, maximum, acceleration, duration, frame, state):
        before = dict(course_locked=state.course_locked, lock_counter=state.lock_counter)
        probe.write(bullet+0xE8, '<ddd', *velocity)
        probe.write(bullet+0x105, '<B', state.course_locked)
        probe.write(bullet+0x108, '<i', state.lock_counter)
        probe.write(bullet+0x110, '<i', maximum)
        probe.write(projectile+0x2D0, '<i', acceleration)
        probe.write(projectile+0x2E0, '<i', duration)
        probe.write(0xA8ED84, '<i', frame)
        uc.reg_write(UC_X86_REG_EBP, bullet)
        uc.reg_write(UC_X86_REG_ESP, stack)
        probe.trace = []
        uc.emu_start(0x4668D9, 0x466B0C, count=10000)
        actual_velocity = struct.unpack('<ddd', uc.mem_read(bullet+0xE8, 24))
        actual_locked = bool(uc.mem_read(bullet+0x105, 1)[0])
        actual_counter = struct.unpack('<i', uc.mem_read(bullet+0x108, 4))[0]
        expected_velocity = state.update(velocity, maximum, acceleration, duration, frame)
        case = dict(velocity=velocity, maximum=maximum, acceleration=acceleration,
                    lock_duration=duration, frame=frame, before=before,
                    actual_velocity=actual_velocity, expected_velocity=expected_velocity,
                    actual_locked=actual_locked, actual_counter=actual_counter,
                    expected_locked=state.course_locked, expected_counter=state.lock_counter)
        assert (actual_velocity, actual_locked, actual_counter) == (
            expected_velocity, state.course_locked, state.lock_counter), case
        cases.append(case)
        return actual_velocity

    for velocity, maximum, acceleration, duration, locked, frame in itertools.product(
            ((0., 0., 0.), (1., 0., 0.), (50.2, 30.5, -10.9), (100., 0., 0.)),
            (-10, 0, 1, 39, 40, 100), (-3, 0, 1, 3, 7), (-1, 0, 1, 3),
            (False, True), (0, 1)):
        check(velocity, maximum, acceleration, duration, frame, HomingSpeed(locked))
    for maximum, acceleration, duration in itertools.product((20, 39, 40, 100), (1, 3, 7), (0, 1, 8)):
        state, velocity = HomingSpeed(), (1., -.25, .125)
        for frame in range(30):
            velocity = check(velocity, maximum, acceleration, duration, frame, state)
    pe, decoder = pefile.PE(data=probe.raw), Cs(CS_ARCH_X86, CS_MODE_32)
    instructions = [dict(address=hex(i.address), bytes=i.bytes.hex(),
                          instruction=i.mnemonic+' '+i.op_str)
                    for i in decoder.disasm(pe.get_data(0x4668D9-0x400000, 0x233), 0x4668D9)]
    (ROOT/'zizouqi/evidence/engine/homing-speed-probe.json').write_text(json.dumps(dict(
        sha256=hashlib.sha256(probe.raw).hexdigest(), fpu_control_word='0xE7F',
        scope='Continuous original speed/course-lock stage with actual approximate square root; '
              'excludes initial lock setup, target queries, guidance and map/collision',
        instructions=instructions, cases=cases), indent=2)+'\n', encoding='utf-8')
    print(f'{len(cases)} current-EXE homing speed/course-lock cases matched')


if __name__ == '__main__':
    main()
