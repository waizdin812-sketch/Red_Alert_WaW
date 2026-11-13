"""Original Infantry weapon getter: rank fallback and unchecked index contract."""
import hashlib
import json
import struct
from pathlib import Path
import pefile
from unicorn import Uc, UC_ARCH_X86, UC_MODE_32
from unicorn.x86_const import UC_X86_REG_ECX, UC_X86_REG_ESP, UC_X86_REG_EAX, UC_X86_REG_EIP
from export_infantry_pe_evidence import EXPECTED_SHA256


def main():
    output = Path('log/gamemd_infantry_weapon_getter_probe_20261111.json')
    if output.exists(): raise FileExistsError(output)
    raw = Path('gamemd.exe').read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    assert digest == EXPECTED_SHA256
    pe = pefile.PE(data=raw, fast_load=True)
    mapped = pe.get_memory_mapped_image()
    cases = []
    for index in (-2, -1, 0, 1, 5, 11, 18):
        for elite in (False, True):
            for filled in (False, True):
                u = Uc(UC_ARCH_X86, UC_MODE_32)
                base = pe.OPTIONAL_HEADER.ImageBase
                u.mem_map(base, (max(len(mapped), pe.OPTIONAL_HEADER.SizeOfImage)+4095)&~4095)
                u.mem_write(base, mapped)
                obj, typ, sp, stop = 0x20000000, 0x20002000, 0x30008000, 0x3000F000
                u.mem_map(obj, 0x10000); u.mem_map(0x30000000, 0x10000)
                def w(a, v): u.mem_write(a, struct.pack('<I', v&0xFFFFFFFF))
                w(obj, 0x7EB058); w(obj+0x6C0, typ)
                u.mem_write(obj+0x150, struct.pack('<f', 3.0 if elite else 0.0))
                # Deliberately mapped synthetic memory for invalid indices; do not dereference returned records.
                w(typ+0xA94+28*index, 0x20009000 if filled else 0)
                w(sp, stop); w(sp+4, index)
                u.reg_write(UC_X86_REG_ESP, sp); u.reg_write(UC_X86_REG_ECX, obj)
                u.emu_start(0x70E140, stop, timeout=1000000, count=200)
                expected = 0 if index == -1 else typ+(0xA94 if elite and filled else 0x898)+28*index
                actual = u.reg_read(UC_X86_REG_EAX)
                assert actual == expected, (index, elite, filled, hex(actual), hex(expected))
                assert u.reg_read(UC_X86_REG_EIP) == stop
                assert u.reg_read(UC_X86_REG_ESP) == sp+8
                cases.append(dict(index=index, elite=elite, elite_record_filled=filled, returned=hex(actual), passed=True))
    with output.open('x', encoding='utf-8') as f:
        json.dump(dict(binary_sha256=digest, passed=len(cases), cases=cases,
                       limitations=['No stubs; real getter, Infantry type getter and rank predicate execute on synthetic objects.',
                                    'Indices -2 and 18 probe arithmetic only; neither is asserted valid. No weapon firing or record dereference.',
                                    'No game, save, inventory, event or multiplayer validation.']), f, indent=2)
    print(json.dumps(dict(output=str(output), passed=len(cases))))


if __name__ == '__main__': main()
