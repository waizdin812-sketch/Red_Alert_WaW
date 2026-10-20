"""Execute the normal burst-delay branch with explicit synthetic RNG results."""
import hashlib
import json
import struct
from capstone import Cs, CS_ARCH_X86, CS_MODE_32
import pefile
from unicorn.x86_const import (UC_X86_REG_EAX, UC_X86_REG_ESI, UC_X86_REG_EDI,
                              UC_X86_REG_ESP, UC_X86_REG_EIP)
from .damage_probe import DamageProbe
from zizouqi.assets import ROOT
from zizouqi.weapons import rearm_frames


class BurstProbe(DamageProbe):
    def _instruction(self, emulator, address, size, user_data):
        super()._instruction(emulator, address, size, user_data)
        if address == 0x65C7E0:
            stack = emulator.reg_read(UC_X86_REG_ESP)
            ret, low, high = struct.unpack('<III', emulator.mem_read(stack, 12))
            assert (low, high) == (3, 5)
            emulator.reg_write(UC_X86_REG_EAX, self.random_value)
            emulator.reg_write(UC_X86_REG_ESP, stack+12)
            emulator.reg_write(UC_X86_REG_EIP, ret)

    def run_branch(self, burst, index, delays, vehicle, random_value):
        unit, weapon, unit_type = 0x20006000, 0x20007000, 0x20008000
        self.write(unit+0x3B8, '<i', index)
        self.write(unit+0x6C4, '<I', unit_type)
        self.write(weapon+0x9C, '<i', burst)
        self.write(unit_type+0xE48, '<4i', *delays)
        self.random_value = random_value
        emulator = self.emulator
        emulator.reg_write(UC_X86_REG_EAX, unit if vehicle else 0)
        emulator.reg_write(UC_X86_REG_ESI, unit)
        emulator.reg_write(UC_X86_REG_EDI, weapon)
        emulator.reg_write(UC_X86_REG_ESP, 0x30010000)
        self.trace = []
        emulator.emu_start(0x6FD04E, 0x6FD09E, timeout=1000000, count=1000)
        assert emulator.reg_read(UC_X86_REG_EIP) == 0x6FD09E
        return struct.unpack('<i', emulator.mem_read(emulator.reg_read(UC_X86_REG_ESP), 4))[0]


def main():
    probe = BurstProbe(ROOT/'gamemd.exe')
    cases = []
    for vehicle in (False, True):
        for burst in (1, 2, 4, 7):
            for index in range(1, burst+1):
                for random_value in (3, 4, 5):
                    delays = [0, 15, -1, 6]
                    result = probe.run_branch(burst, index, delays, vehicle, random_value)
                    class FixtureRandom:
                        def randint(self, low, high):
                            assert (low, high) == (3, 5)
                            return random_value
                    weapon = dict(burst=burst, burst_delays=delays if vehicle else [], rof_frames=30)
                    expected = rearm_frames(weapon, index, FixtureRandom())
                    assert (30 if result == -1 else result) == expected
                    cases.append(dict(vehicle=vehicle, burst=burst, shots=index,
                        delays=delays, injected_rng=random_value, result=result,
                        trace=list(probe.trace)))
    output = ROOT/'zizouqi/evidence/engine/burst-probe.json'
    pe = pefile.PE(data=probe.raw)
    decoder = Cs(CS_ARCH_X86, CS_MODE_32)
    blocks = {}
    for name, address, length in (
        ('unit_ini_burst_delays', 0x747B03, 0x46),
        ('normal_delay_selection', 0x6FD04E, 0x50),
        ('rearm_return_values', 0x6FD1F1, 0x11),
        ('fire_increment_and_timers', 0x6FF274, 0x5D),
        ('fire_error_rearm_gate', 0x6FC94F, 0x32),
        ('patched_rearm_gate', 0xC2D501, 0x1D),
        ('use_rof_as_burst_delays_ini', 0xC2D4E1, 0x1F),
        ('patched_burst_timer_gate', 0xC2D11E, 0x44)):
        blocks[name] = [dict(address=hex(i.address), bytes=i.bytes.hex(),
            instruction=i.mnemonic+' '+i.op_str) for i in decoder.disasm(
                pe.get_data(address-pe.OPTIONAL_HEADER.ImageBase, length), address)]
    output.write_text(json.dumps(dict(sha256=hashlib.sha256(probe.raw).hexdigest(),
        scope='Normal delay selection only, RNG return injected; not full FireAt or ROF modifiers',
        blocks=blocks, cases=cases), indent=2)+'\n', encoding='utf-8')
    print(f'{len(cases)} current-EXE burst delay branches verified')


if __name__ == '__main__':
    main()
