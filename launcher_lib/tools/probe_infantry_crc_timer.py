"""Execute original Infantry CRC suffix and scalar CRC routines, no stubs."""
import hashlib
import json
import struct
from pathlib import Path
import pefile
from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE
from unicorn.x86_const import UC_X86_REG_ESI, UC_X86_REG_EDI, UC_X86_REG_ESP, UC_X86_REG_EIP
from export_infantry_pe_evidence import EXPECTED_SHA256


def main():
    output = Path('log/gamemd_infantry_crc_timer_probe_20261111.json')
    if output.exists(): raise FileExistsError(output)
    raw = Path('gamemd.exe').read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    assert digest == EXPECTED_SHA256
    pe = pefile.PE(data=raw, fast_load=True)
    mapped = pe.get_memory_mapped_image()
    cases = []
    fixtures = [('remaining10a', 90, 20, 10), ('remaining10b', 95, 15, 10),
                ('at_expiry', 90, 10, 0), ('past_expiry', 80, 10, 0),
                ('stopped_duration20', -1, 20, 20), ('stopped_zero', -1, 0, 0)]
    for name, start, duration, remaining in fixtures:
        u = Uc(UC_ARCH_X86, UC_MODE_32)
        base = pe.OPTIONAL_HEADER.ImageBase
        u.mem_map(base, (max(len(mapped), pe.OPTIONAL_HEADER.SizeOfImage)+4095)&~4095)
        u.mem_write(base, mapped)
        obj, crc, sp = 0x20000000, 0x20002000, 0x30008000
        u.mem_map(obj, 0x10000); u.mem_map(0x30000000, 0x10000)
        def w(a, v): u.mem_write(a, struct.pack('<I', v&0xFFFFFFFF))
        def r(a): return struct.unpack('<I', bytes(u.mem_read(a, 4)))[0]
        w(0xA8ED84, 100); w(obj+0x6C4, 28); w(obj+0x6C8, start)
        w(obj+0x6D0, duration); w(obj+0x6D4, 7)
        u.mem_write(obj+0x6D9, bytes([0, 1, 1, 0, 1]))
        u.reg_write(UC_X86_REG_ESI, obj); u.reg_write(UC_X86_REG_EDI, crc)
        u.reg_write(UC_X86_REG_ESP, sp)
        scalars, booleans = [], []
        def hook(engine, address, size, _):
            if address in (0x4A1D50, 0x4A1CA0):
                value = r(engine.reg_read(UC_X86_REG_ESP)+4)
                (scalars if address == 0x4A1D50 else booleans).append(value if address == 0x4A1D50 else value&255)
        u.hook_add(UC_HOOK_CODE, hook)
        u.emu_start(0x521C9E, 0x521D2B, timeout=1000000, count=4000)
        assert u.reg_read(UC_X86_REG_EIP) == 0x521D2B
        assert u.reg_read(UC_X86_REG_ESP) == sp
        assert scalars == [28, remaining, 7], (name, scalars)
        assert booleans == [0, 1, 1, 0, 1]
        cases.append(dict(name=name, start=start, duration=duration, frame=100,
                          scalar_inputs=scalars, boolean_inputs=booleans,
                          crc_state=bytes(u.mem_read(crc, 12)).hex(), passed=True))
    assert cases[0]['crc_state'] == cases[1]['crc_state']
    assert cases[2]['crc_state'] == cases[3]['crc_state'] == cases[5]['crc_state']
    assert len({cases[i]['crc_state'] for i in (0, 2, 4)}) == 3
    with output.open('x', encoding='utf-8') as f:
        json.dump(dict(binary_sha256=digest, passed=len(cases), cases=cases,
                       limitations=['Synthetic objects/frame; executes suffix only, excluding parent Foot CRC.',
                                    'Original scalar/boolean/CRC byte routines execute, no stubs. Hooks observe inputs only.',
                                    'Captured accumulator includes pending bytes; not the final whole-object or frame CRC.',
                                    'No multiplayer, save/load or new-state implementation.']), f, indent=2)
    print(json.dumps(dict(output=str(output), passed=len(cases))))


if __name__ == '__main__': main()
