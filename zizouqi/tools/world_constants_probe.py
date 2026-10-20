"""Execute the original startup initializers used by Bullet height gates."""
import hashlib
import json
import re
import struct

import pefile
from capstone import Cs, CS_ARCH_X86, CS_MODE_32
from unicorn.x86_const import UC_X86_REG_ESP, UC_X86_REG_FPCW

from .damage_probe import DamageProbe
from zizouqi.assets import ROOT


def main():
    probe = DamageProbe(ROOT/'gamemd.exe')
    pe = pefile.PE(data=probe.raw)
    table_address = 0x8127F4
    initializers = struct.unpack('<7I', pe.get_data(table_address-0x400000, 28))
    assert initializers == (0x4660D0, 0x466100, 0x466120, 0x466140,
                            0x466160, 0x466180, 0x4661A0)
    cases = []
    for control_word in (0x27F, 0xE7F):
        probe.emulator.reg_write(UC_X86_REG_FPCW, control_word)
        stages = []
        for address in initializers:
            stack = 0x30010000
            probe.write(stack, '<I', 0x10000000)
            probe.emulator.reg_write(UC_X86_REG_ESP, stack)
            probe.trace = []
            probe.emulator.emu_start(address, 0x10000000, count=200000)
            assert probe.emulator.reg_read(UC_X86_REG_ESP) == stack+4, probe.trace[-10:]
            stages.append(dict(address=hex(address), instructions=len(probe.trace)))
        values = {hex(address): struct.unpack('<d', probe.emulator.mem_read(address, 8))[0]
                  for address in (0x89DDF8, 0x89DE00, 0x89DDD8)}
        level_height = struct.unpack('<i', probe.emulator.mem_read(0x89DE70, 4))[0]
        cases.append(dict(initial_control_word=hex(control_word), stages=stages,
                          values=values, level_height=level_height))
        assert level_height == 104, cases[-1]
    decoder = Cs(CS_ARCH_X86, CS_MODE_32)
    instructions, references = {}, {}
    for address, length in ((0x4660D0, 0x28), (0x466100, 0x13),
                             (0x466120, 0x13), (0x466140, 0x13), (0x466160, 0x13),
                             (0x466180, 0x13), (0x4661A0, 0x31)):
        instructions[hex(address)] = [dict(address=hex(i.address), bytes=i.bytes.hex(),
                                         instruction=i.mnemonic+' '+i.op_str)
            for i in decoder.disasm(pe.get_data(address-0x400000, length), address)]
        references[hex(address)] = [hex(0x400000+pe.get_rva_from_offset(match.start()))
            for match in re.finditer(re.escape(struct.pack('<I', address)), probe.raw)]
    output = ROOT/'zizouqi/evidence/engine/world-constants-probe.json'
    output.write_text(json.dumps(dict(sha256=hashlib.sha256(probe.raw).hexdigest(),
        scope='Original initializer table slice in stored order and CRT math calls; '
              'initializer pointer references retained; not a live startup observation',
        table_address=hex(table_address), initializers=[hex(a) for a in initializers],
        instructions=instructions, initializer_references=references, cases=cases),
        indent=2)+'\n', encoding='utf-8')
    print('2 current-EXE startup constant chains produce level height 104')


if __name__ == '__main__':
    main()
