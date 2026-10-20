"""Compare Facing SetDesired/Current/SetROT to isolated actual EXE calls."""
import hashlib
import json
from random import Random
import struct
from unicorn.x86_const import UC_X86_REG_EAX, UC_X86_REG_ECX, UC_X86_REG_ESP
from .damage_probe import DamageProbe
from zizouqi.assets import ROOT
from zizouqi.facing import Facing


def main():
    probe = DamageProbe(ROOT/'gamemd.exe')
    emulator = probe.emulator
    address, output, argument = 0x20010000, 0x20011000, 0x20012000

    def call(function, arg):
        probe.write(0x30010000, '<II', 0x10000000, arg)
        emulator.reg_write(UC_X86_REG_ESP, 0x30010000)
        emulator.reg_write(UC_X86_REG_ECX, address)
        probe.trace = []
        emulator.emu_start(function, 0x10000000, timeout=1000000, count=10000)
        return emulator.reg_read(UC_X86_REG_EAX)

    cases = []
    rng = Random(0x4C93D0)
    for rot in (-1, 0, 1, 3, 8, 127, 128, 300):
        facing = Facing()
        probe.write(address, '<IIiiiI', 0, 0, 0, 0, 0, 0)
        facing.set_rot(rot)
        call(0x4C9680, rot & 0xFFFFFFFF)
        assert struct.unpack('<H', emulator.mem_read(address+20, 2))[0] == facing.rate
        frame = 0
        for _ in range(20):
            frame += rng.randrange(0, 12)
            target = rng.randrange(65536)
            probe.write(0xA8ED84, '<i', frame)
            probe.write(argument, '<I', target)
            changed = call(0x4C9220, argument) & 255
            assert changed == facing.set_desired(target, frame)
            actual = struct.unpack('<IIiiiI', emulator.mem_read(address, 24))
            assert actual[0] & 65535 == facing.desired
            assert actual[1] & 65535 == facing.start
            assert actual[2] == facing.started and actual[4] == facing.duration
            for elapsed in (0, 1, 3, 10, 128):
                probe.write(0xA8ED84, '<i', frame+elapsed)
                call(0x4C93D0, output)
                current = struct.unpack('<H', emulator.mem_read(output, 2))[0]
                expected = facing.current(frame+elapsed)
                assert current == expected, (rot, frame, target, elapsed, current, expected)
                cases.append(dict(rot=rot, frame=frame, target=target, elapsed=elapsed,
                    desired=facing.desired, start=facing.start, rate=facing.rate,
                    started=facing.started, duration=facing.duration, result=current))
    (ROOT/'zizouqi/evidence/engine/facing-probe.json').write_text(json.dumps(dict(
        sha256=hashlib.sha256(probe.raw).hexdigest(),
        scope='SetROT, SetDesired and Current only; synthetic engine frame counter and state',
        cases=cases), indent=2)+'\n', encoding='utf-8')
    print(f'{len(cases)} current-EXE Facing samples matched')


if __name__ == '__main__':
    main()
