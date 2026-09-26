"""Replay actual NPSE radio instructions against synthetic linked objects.

These are Techno/Radio state tests, NOT a complete Aircraft/Building simulation
and NOT evidence of two-client RE. No game binary is modified or launched.
Run: conda run -n waw2 python -B tests/np2/test_airport_native.py
"""
from pathlib import Path
import hashlib
import struct
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import capstone
from capstone.x86 import X86_OP_IMM, X86_OP_MEM
import pefile
from launcher_lib.core.patch.ini_auto_loading_payload import X86
from tests.np2.airport_untether_payload import build_restore_tether
from tests.np2.test_attribution_native import BIAS, BRIDGE, Fixture, dword, run_fixtures, RESULT, STACK

IMAGE_HASH = 'e438cd602f7ad03ea1bec4be9b9ae057766d14d168a6f69e869caed30b5dbf41'
AIRPORT = BIAS + 0xE01000
PLANES = [BIAS + 0xE02000 + i * 0x1000 for i in range(4)]
VTABLE = BIAS + 0xE08000
LINKS = BIAS + 0xE09000
HISTORY = BIAS + 0xE0A000


class Engine:
    def __init__(self):
        self.data = (Path(__file__).resolve().parents[2] / 'gamemd_359.exe').read_bytes()
        assert hashlib.sha256(self.data).hexdigest() == IMAGE_HASH
        self.pe = pefile.PE(data=self.data)

    def read(self, start, end):
        offset = self.pe.get_offset_from_rva(start-0x400000)
        return self.data[offset:offset+end-start]

    def code(self, f, start, end):
        original = self.read(start, end)
        relocated = bytearray(original)
        cs = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
        cs.detail = True
        consumed = 0
        for ins in cs.disasm(original, start):
            consumed += ins.size
            for operand in ins.operands:
                if operand.type == X86_OP_MEM and 0x400000 <= operand.mem.disp < 0xD00000:
                    assert ins.disp_size == 4
                    struct.pack_into('<I', relocated, ins.address-start+ins.disp_offset,
                                     operand.mem.disp+BIAS)
                elif operand.type == X86_OP_IMM and ins.mnemonic not in ('call', 'jmp') \
                        and not ins.mnemonic.startswith('j') and 0x400000 <= operand.imm < 0xD00000:
                    assert ins.imm_size == 4
                    struct.pack_into('<I', relocated, ins.address-start+ins.imm_offset,
                                     operand.imm+BIAS)
            # All original code retains the same uniform bias, so relative
            # displacements (including cross-function calls) are unchanged.
        assert consumed == len(original), (hex(start), consumed, len(original))
        f.put(start+BIAS, bytes(relocated))

    def table(self, f, start, count):
        values = struct.unpack('<%dI' % count, self.read(start, start+count*4))
        f.put(start+BIAS, dword(*(value+BIAS for value in values)))

    def install(self, f):
        for start, end in ((0x6F4AB0, 0x6F4E5A), (0x65A820, 0x65A969),
                           (0x65A970, 0x65AA75), (0x65AAA0, 0x65AABA),
                           (0x5F5320, 0x5F5385), (0x40DD70, 0x40DD99)):
            self.code(f, start, end)
        self.table(f, 0x6F4E5C, 11)
        f.put(BIAS+0x6F4E88, self.read(0x6F4E88, 0x6F4EA5))
        self.table(f, 0x40DD9C, 2)
        f.put(BIAS+0x40DDA4, self.read(0x40DDA4, 0x40DDB3))
        f.put(BIAS+0xA8EC30, dword(0))


def fixture(engine, count, direction, patch_mode, command=3):
    f = Fixture('radio count=%d direction=%s patch=%s command=%d' % (count, direction, patch_mode, command))
    engine.install(f)
    f.put(VTABLE+0x194, dword(BIAS+0x6F4AB0))
    f.put(VTABLE+0x278, dword(BIAS+0x65AAA0))
    f.put(VTABLE+0x27C, dword(BIAS+0x65A970))
    f.put(VTABLE+0x2C, dword(BIAS+0xD04000))
    f.put(BIAS+0xD04000, b'\xb8'+dword(2)+b'\xc3')  # Techno RTTI filter accepts aircraft
    for i, obj in enumerate([AIRPORT] + PLANES[:count]):
        f.put(obj, dword(VTABLE))
        f.put(obj+0x418, dword(1))
        f.put(obj+0xE4, dword(LINKS+i*0x20))
        f.put(obj+0xE8, dword(count if i == 0 else 1))
        f.put(LINKS+i*0x20, dword(*(PLANES[:count] if i == 0 else [AIRPORT])))
    if patch_mode != 'original':
        f.prototype(BRIDGE, build_restore_tether(BRIDGE, exclude_sender=patch_mode == 'exclude_sender'))
        hook = X86(BIAS+0x6F4BB3)
        hook.jump(BRIDGE)
        hook.emit(b'\x90\x90')
        f.put(BIAS+0x6F4BB3, hook.finish()[0])
    for i, plane in enumerate(PLANES[:count]):
        sender, recipient = (plane, AIRPORT) if direction == 'plane' else (AIRPORT, plane)
        f.x.emit(b'\x68'+dword(recipient)+b'\x6a'+bytes((command,))+b'\xb9'+dword(sender))
        f.x.call(BIAS+0x65AAA0)
        f.x.emit(b'\xa1'+dword(AIRPORT+0x418)+b'\xa3'+dword(HISTORY+i*8))
        f.x.emit(b'\xa1'+dword(plane+0x418)+b'\xa3'+dword(HISTORY+i*8+4))
        # Baseline expectations document the defect without pretending it is
        # RE. Candidate expectations will expose any asymmetric failure.
        if patch_mode == 'original':
            f.expect(HISTORY+i*8, 0)
            f.expect(HISTORY+i*8+4, 0 if i == 0 or (command == 25 and direction == 'airport') else 1)
        else:
            f.expect(HISTORY+i*8, int(i < count-1))
            f.expect(HISTORY+i*8+4, 0)
    for i in range(count):
        f.expect(LINKS+i*4, 0 if command == 3 else PLANES[i])
        f.expect(LINKS+(i+1)*0x20, 0 if command == 3 else AIRPORT)
    for offset, reg in ((0, 'edi'), (4, 'esi'), (8, 'ebp'), (16, 'ebx')):
        f.expect(RESULT+offset, f.registers[reg])
    f.expect(RESULT+12, STACK-4)
    f.capture(f.x.base_va+len(f.x.code))
    return f


if __name__ == '__main__':
    engine = Engine()
    modes = [sys.argv[1]] if len(sys.argv) > 1 else ['original', 'exclude_sender']
    assert all(mode in ('original', 'scan_all', 'exclude_sender') for mode in modes)
    run_fixtures([fixture(engine, n, direction, mode, command=command)
                  for mode in modes for command in (3, 25)
                  for n in (1, 4) for direction in ('plane', 'airport')])
