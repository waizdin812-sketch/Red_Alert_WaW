"""Bounded original update prefix; intercept PlayAnim, not gameplay."""
import hashlib
import json
import struct
from pathlib import Path

import pefile
from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE
from unicorn.x86_const import UC_X86_REG_ESI, UC_X86_REG_ESP, UC_X86_REG_EIP
from export_infantry_pe_evidence import EXPECTED_SHA256


def main():
    output = Path('log/gamemd_infantry_update_deploy_idle_20261111.json')
    if output.exists():
        raise FileExistsError(output)
    raw = Path('gamemd.exe').read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    assert digest == EXPECTED_SHA256
    pe = pefile.PE(data=raw, fast_load=True)
    mapped = pe.get_memory_mapped_image()
    cases = []
    for sequence in (0, 3, 27, 28, 29, 30, 31):
        for flag in (0, 1):
            for target in (0, 0x20002000):
                u = Uc(UC_ARCH_X86, UC_MODE_32)
                base = pe.OPTIONAL_HEADER.ImageBase
                u.mem_map(base, (max(len(mapped), pe.OPTIONAL_HEADER.SizeOfImage)+4095)&~4095)
                u.mem_write(base, mapped)
                obj, sp = 0x20000000, 0x30008000
                u.mem_map(obj, 0x10000)
                u.mem_map(0x30000000, 0x10000)
                def w(a, v):
                    u.mem_write(a, struct.pack('<I', v))
                def r(a):
                    return struct.unpack('<I', bytes(u.mem_read(a, 4)))[0]
                w(obj, 0x7EB058)
                w(obj+0x6C4, sequence)
                w(obj+0x10C, target)
                u.mem_write(obj+0x68D, bytes([flag]))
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
                u.emu_start(0x51BDE7, 0x51BE3E, timeout=1000000, count=100)
                eligible = flag == 1 and target == 0
                expected = [[28 if 27 <= sequence <= 30 else 0, 0, 0]] if eligible else []
                actual_flag = bytes(u.mem_read(obj+0x68D, 1))[0]
                assert calls == expected, (sequence, flag, target, calls)
                assert actual_flag == (0 if eligible else flag)
                assert u.reg_read(UC_X86_REG_EIP) == 0x51BE3E
                assert u.reg_read(UC_X86_REG_ESP) == sp
                cases.append(dict(sequence=sequence, flag68D=flag, target10C=hex(target),
                                  calls=calls, flag_after=actual_flag, trace=trace, passed=True))
    result = dict(binary_sha256=digest, entry='0x51BDE7', stop='0x51BE3E',
                  count=len(cases), passed=len(cases), cases=cases,
                  limitations=['Synthetic object and stack; begins inside Infantry update.',
                               'Actual vtable resolves +558 to 51D6F0; PlayAnim is intercepted and its three arguments captured, its body is not executed.',
                               'No game tick, transition lifecycle, multiplayer or patch validation. Field +68D business meaning is not established.'])
    with output.open('x', encoding='utf-8') as f:
        json.dump(result, f, indent=2)
    print(json.dumps(dict(output=str(output), passed=len(cases), sha256=digest)))


if __name__ == '__main__':
    main()
