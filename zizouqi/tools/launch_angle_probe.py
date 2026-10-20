"""Execute the current EXE's inner ballistic angle solver in synthetic memory."""
import hashlib
import json
import math
import struct

import pefile
from capstone import Cs, CS_ARCH_X86, CS_MODE_32
from unicorn.x86_const import UC_X86_REG_EAX, UC_X86_REG_ECX, UC_X86_REG_EDX, UC_X86_REG_ESP

from .damage_probe import DamageProbe
from zizouqi.assets import ROOT
from zizouqi.ballistics import launch_angle, launch_pitch, pitch_velocity, _float32_chop, _sine_entry


def main():
    probe = DamageProbe(ROOT/'gamemd.exe')
    pe = pefile.PE(data=probe.raw)
    table_bytes = pe.get_data(0x859094-0x400000, 4097*4)
    table = struct.unpack('<4097f', table_bytes)
    for index, value in enumerate(table):
        assert value == _float32_chop(math.asin(index/2048-1)), index
    sine_bytes = pe.get_data(0x84F084-0x400000, 10240*4)
    for index, value in enumerate(struct.unpack('<10240f', sine_bytes)):
        assert value == _sine_entry(index), index
    cases = []
    pitch_cases = []
    velocity_cases = []
    undefined_pitch_cases = []
    emulator = probe.emulator
    for speed in (1, 20, 40, 72, 102, 200):
        for distance in (1, 128, 256, 768, 1472, 2048):
            for height in (-512, -100, 0, 100):
                for gravity in (1., 3., 6.):
                    for lobber in (False, True):
                        probe.write(0x20008000, '<d', -999.)
                        probe.write(0x30010000, '<IiidI', 0x10000000,
                                    distance, height, gravity, 0x20008000)
                        emulator.reg_write(UC_X86_REG_ESP, 0x30010000)
                        emulator.reg_write(UC_X86_REG_ECX, int(lobber))
                        emulator.reg_write(UC_X86_REG_EDX, speed)
                        probe.trace = []
                        emulator.emu_start(0x48A9D0, 0x10000000,
                                           timeout=1000000, count=10000)
                        success = bool(emulator.reg_read(UC_X86_REG_EAX) & 255)
                        actual = struct.unpack('<d', emulator.mem_read(0x20008000, 8))[0] if success else None
                        expected = launch_angle(speed, distance, height, gravity, lobber)
                        case = dict(speed=speed, distance=distance, height=height,
                                    gravity=gravity, lobber=lobber, actual=actual, expected=expected)
                        assert actual == expected, case
                        cases.append(case)
                        probe.write(0x20008000, '<I', 0)
                        probe.write(0x30010000, '<IiidI', 0x10000000,
                                    distance, height, gravity, 0x20008000)
                        emulator.reg_write(UC_X86_REG_ESP, 0x30010000)
                        emulator.reg_write(UC_X86_REG_ECX, int(lobber))
                        emulator.reg_write(UC_X86_REG_EDX, speed)
                        emulator.emu_start(0x48A8D0, 0x10000000,
                                           timeout=1000000, count=10000)
                        success = bool(emulator.reg_read(UC_X86_REG_EAX) & 255)
                        pitch = struct.unpack('<H', emulator.mem_read(0x20008000, 2))[0] if success else None
                        expected_pitch = launch_pitch(speed, distance, height, gravity, lobber)
                        if expected is not None and not lobber and launch_angle(speed, distance+1, height, gravity) is None:
                            undefined_pitch_cases.append(dict(case, observed_pitch=pitch,
                                reason='Wrapper compares unwritten stack local after second solver fails'))
                            continue
                        assert pitch == expected_pitch, dict(case, pitch=pitch, expected_pitch=expected_pitch)
                        pitch_cases.append(dict(case, pitch=pitch, expected_pitch=expected_pitch))
                        if pitch is not None:
                            stack = 0x30010000
                            probe.write(stack+0x80, '<H', pitch)
                            probe.write(stack+0x50, '<ddd', speed*.6, speed*.8, 0.)
                            probe.write(stack+0xA0, '<d', speed)
                            emulator.reg_write(UC_X86_REG_ESP, stack)
                            emulator.emu_start(0x6FEF6E, 0x6FF000,
                                               timeout=1000000, count=10000)
                            actual_velocity = struct.unpack('<ddd', emulator.mem_read(stack+0x50, 24))
                            expected_velocity = pitch_velocity(pitch, speed*.6, speed*.8, speed)
                            assert actual_velocity == expected_velocity, (pitch, actual_velocity, expected_velocity)
                            velocity_cases.append(dict(pitch=pitch, horizontal=[speed*.6, speed*.8],
                                magnitude=speed, actual=actual_velocity, expected=expected_velocity))
    decoder = Cs(CS_ARCH_X86, CS_MODE_32)
    instructions = {}
    for name, address, length in (
            ('angle_solver', 0x48A9D0, 0x148),
            ('angle_wrapper', 0x48A8D0, 0xFA),
            ('acos_lookup', 0x4CADB0, 0x28),
            ('pitch_velocity', 0x6FEF6E, 0x92),
            ('sin_lookup', 0x4CACB0, 0x42),
            ('cos_lookup', 0x4CAD00, 0x49),
            ('firing_angle_call', 0x6FECFC, 0x2E)):
        instructions[name] = [dict(address=hex(i.address), bytes=i.bytes.hex(),
                                  instruction=i.mnemonic+' '+i.op_str)
                             for i in decoder.disasm(pe.get_data(address-0x400000, length), address)]
    output = ROOT/'zizouqi/evidence/engine/launch-angle-probe.json'
    output.write_text(json.dumps(dict(sha256=hashlib.sha256(probe.raw).hexdigest(),
        scope='Angle solver, pitch wrapper and pitch velocity block; excludes full FireAt, collision and timing',
        fpu_control_word='0xE7F', instructions=instructions,
        asin_table=dict(address='0x859094', entries=4097,
                        sha256=hashlib.sha256(table_bytes).hexdigest()),
        sine_table=dict(address='0x84F084', entries=10240,
                        sha256=hashlib.sha256(sine_bytes).hexdigest()),
        cases=cases, pitch_cases=pitch_cases, velocity_cases=velocity_cases,
        undefined_pitch_cases=undefined_pitch_cases), indent=2)+'\n', encoding='utf-8')
    print(f'{len(cases)} angles, {len(pitch_cases)} pitches, {len(velocity_cases)} velocities, '
          '4097 asin and 10240 sine entries matched current EXE')


if __name__ == '__main__':
    main()
