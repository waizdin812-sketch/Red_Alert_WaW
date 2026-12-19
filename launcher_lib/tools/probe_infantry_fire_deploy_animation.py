"""Execute two bounded original animation branches; intercept PlayAnim only."""
import hashlib
import json
import struct
from pathlib import Path
import pefile
from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE
from unicorn.x86_const import UC_X86_REG_EBP, UC_X86_REG_ESI, UC_X86_REG_ESP, UC_X86_REG_EIP
from export_infantry_pe_evidence import EXPECTED_SHA256


def main():
    output = Path('log/gamemd_infantry_fire_deploy_animation_20261111.json')
    if output.exists():
        raise FileExistsError(output)
    raw = Path('gamemd.exe').read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    assert digest == EXPECTED_SHA256
    pe = pefile.PE(data=raw, fast_load=True)
    mapped = pe.get_memory_mapped_image()
    cases = []
    for entry, stop in ((0x5209FD, 0x520A57), (0x51DAF0, 0x51DB46)):
        for sequence in (0, 3, 27, 28, 29, 30, 31):
            for prone in (0, 1):
                u = Uc(UC_ARCH_X86, UC_MODE_32)
                base = pe.OPTIONAL_HEADER.ImageBase
                u.mem_map(base, (max(len(mapped), pe.OPTIONAL_HEADER.SizeOfImage)+4095)&~4095)
                u.mem_write(base, mapped)
                obj, sp = 0x20000000, 0x30008000
                u.mem_map(obj, 0x10000)
                u.mem_map(0x30000000, 0x10000)
                def w(a, v): u.mem_write(a, struct.pack('<I', v))
                def r(a): return struct.unpack('<I', bytes(u.mem_read(a, 4)))[0]
                w(obj, 0x7EB058)
                w(obj+0x6C4, sequence)
                u.mem_write(obj+0x6DB, bytes([prone]))
                u.mem_write(obj+0x68D, b'\x01')
                u.reg_write(UC_X86_REG_EBP, obj)
                # Function-entry fixture for 51DAF0; the other entry is inside Fire.
                from unicorn.x86_const import UC_X86_REG_ECX
                u.reg_write(UC_X86_REG_ECX, obj)
                u.reg_write(UC_X86_REG_ESI, obj)
                u.reg_write(UC_X86_REG_ESP, sp)
                calls, trace = [], []
                def hook(engine, address, size, _):
                    trace.append(hex(address))
                    if address == 0x51D6F0:
                        esp = engine.reg_read(UC_X86_REG_ESP)
                        calls.append([r(esp+4), r(esp+8), r(esp+12)])
                        engine.reg_write(UC_X86_REG_EIP, r(esp))
                        engine.reg_write(UC_X86_REG_ESP, esp+16)
                u.hook_add(UC_HOOK_CODE, hook)
                u.emu_start(entry, stop, timeout=1000000, count=100)
                deployed = 27 <= sequence <= 30
                expected = (2 if prone else 28 if deployed else 0) if entry == 0x5209FD else (28 if deployed else 2 if prone else 0)
                assert calls == [[expected, 0, 0]], (hex(entry), sequence, prone, calls)
                assert u.reg_read(UC_X86_REG_EIP) == stop
                assert u.reg_read(UC_X86_REG_ESP) == sp-(20 if entry == 0x51DAF0 else 0)
                flag = bytes(u.mem_read(obj+0x68D, 1))[0]
                assert flag == (0 if entry == 0x5209FD else 1)
                cases.append(dict(entry=hex(entry), stop=hex(stop), sequence=sequence, prone=prone,
                                  calls=calls, flag68D_after=flag, trace=trace, passed=True))
    result = dict(binary_sha256=digest, count=len(cases), passed=len(cases), cases=cases,
                  limitations=['Synthetic memory and stack; two bounded branches only.',
                               'Real Infantry vtable dispatch, but PlayAnim body is intercepted.',
                               'No full firing, mission lifecycle, game, save or multiplayer validation.'])
    with output.open('x', encoding='utf-8') as f:
        json.dump(result, f, indent=2)
    print(json.dumps(dict(output=str(output), passed=len(cases))))


if __name__ == '__main__': main()
