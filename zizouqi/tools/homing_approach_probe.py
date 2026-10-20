"""Execute the homing progress accumulator and early detonation branch."""
import hashlib
import itertools
import json
import struct

from unicorn import UC_HOOK_CODE
from unicorn.x86_const import UC_X86_REG_EBP, UC_X86_REG_EDI, UC_X86_REG_EIP, UC_X86_REG_ESP

from .damage_probe import DamageProbe
from zizouqi.assets import ROOT
from zizouqi.homing import HomingApproach, homing_approach_gain


def main():
    probe = DamageProbe(ROOT/'gamemd.exe')
    uc, stack = probe.emulator, 0x30010000
    bullet, projectile = 0x20005000, 0x20006000
    probe.write(bullet+0xAC, '<I', projectile)
    def stop(uc, address, size, data):
        if address == 0x467B7A:
            uc.reg_write(UC_X86_REG_EIP, 0x467032)
    uc.hook_add(UC_HOOK_CODE, stop)
    records = []
    for locked, samples, total, movement, flags in itertools.product(
            (False, True), (0, 59, 60, 61),
            (-100., 0., 59., 60., 100., 1e10),
            (-100, -1, 0, 1, 60), ((False, False), (True, False), (False, True), (True, True))):
        airburst, very_high = flags
        previous, position, target = (1000, 200, 100), (1000-movement, 210, 80), (100, 50, 0)
        gain = homing_approach_gain(previous, position, target)
        state = HomingApproach(samples, total)
        expected = state.update(gain, locked, airburst, very_high)
        probe.write(bullet+0x105, '<B', locked)
        probe.write(bullet+0x118, '<i', samples)
        probe.write(bullet+0x120, '<d', total)
        probe.write(projectile+0x294, '<B', airburst)
        probe.write(projectile+0x299, '<B', very_high)
        probe.write(stack+0x24, '<iii', *position)
        probe.write(stack+0x30, '<iii', *target)
        probe.write(stack+0x44, '<iii', *previous)
        probe.write(stack+0x18, '<B', 0)
        probe.write(stack+0x20, '<i', 0)
        uc.reg_write(UC_X86_REG_EBP, bullet)
        uc.reg_write(UC_X86_REG_EDI, 1)
        uc.reg_write(UC_X86_REG_ESP, stack)
        uc.emu_start(0x466EB6, 0x467032, count=10000)
        assert struct.unpack('<i', uc.mem_read(stack+0x10, 4))[0] == gain
        actual_samples = struct.unpack('<i', uc.mem_read(bullet+0x118, 4))[0]
        actual_total = struct.unpack('<d', uc.mem_read(bullet+0x120, 8))[0]
        contact = bool(uc.mem_read(stack+0x18, 1)[0])
        assert (actual_samples, actual_total, contact) == (state.samples, state.accumulated, expected), (
            locked, samples, total, gain, flags, actual_total, state)
        assert struct.unpack('<i', uc.mem_read(stack+0x20, 4))[0] == int(expected)
        assert uc.reg_read(UC_X86_REG_ESP) == stack
        records.append(dict(locked=locked, samples=samples, total=total, gain=gain,
            previous=previous, position=position, target=target,
            airburst=airburst, very_high=very_high, result_samples=actual_samples,
            result_total=actual_total, contact=contact))
    (ROOT/'zizouqi/evidence/engine/homing-approach-probe.json').write_text(
        json.dumps(dict(sha256=hashlib.sha256(probe.raw).hexdigest(),
            scope='Original 0x466EB6..0x467032; distance gain and accumulator compared; '
                  'later collision and detonation excluded', records=records), indent=2)+'\n', encoding='utf-8')
    print(f'{len(records)} current-EXE homing approach cases matched')


if __name__ == '__main__':
    main()
