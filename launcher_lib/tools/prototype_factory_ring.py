"""EXE-only x86 ring writer primitive; synthetic placement, no game patch installed.

Single simulation-thread cdecl writer with seven DWORD arguments:
frame, kind, factory, object, queue_count, caller, auxiliary.
Header: next slot, sequence (mod 2**32), saturated retained count.
Each 32-byte record: committed sequence followed by the seven arguments.
No pointer dereferences, imports, allocation, or disk calls in the writer.
"""
import json
import struct
from pathlib import Path


def payload(header, records, capacity):
    if capacity < 2 or capacity & (capacity - 1) or capacity > 65536:
        raise ValueError('Capacity must be a power of two in [2, 65536]')
    if header < 0 or records < 0 or max(header + 12, records + capacity * 32) > 2**32:
        raise ValueError('Ring must fit the x86 address space')
    if header < records + capacity * 32 and records < header + 12:
        raise ValueError('Header and record ranges overlap')
    def d(v): return struct.pack('<I', v)
    code = bytearray(b'\x9c\x60')  # pushfd; pushad
    code += b'\xa1' + d(header)  # eax = next
    code += b'\x89\xc2\xc1\xe2\x05'  # edx = next * 32
    code += b'\x81\xc2' + d(records)
    code += b'\x8d\x7a\x04\x8d\x74\x24\x28'  # dst=record+4; src=arg1
    code += b'\xb9' + d(7) + b'\xfc\xf3\xa5'  # cld; rep movsd
    code += b'\x8b\x0d' + d(header + 4) + b'\x41'  # next sequence
    code += b'\x89\x0a\x89\x0d' + d(header + 4)  # commit record, sequence
    code += b'\x40\x25' + d(capacity - 1) + b'\xa3' + d(header)
    code += b'\x8b\x0d' + d(header + 8)
    code += b'\x81\xf9' + d(capacity) + b'\x73\x07'  # retained saturates
    code += b'\x41\x89\x0d' + d(header + 8)
    code += b'\x61\x9d\xc3'  # popad; popfd; ret (caller cleans args)
    return bytes(code)


def main():
    import random
    from unicorn import Uc, UC_ARCH_X86, UC_MODE_32
    from unicorn.x86_const import (UC_X86_REG_EAX, UC_X86_REG_EBX,
        UC_X86_REG_ECX, UC_X86_REG_EDX, UC_X86_REG_ESI, UC_X86_REG_EDI,
        UC_X86_REG_EBP, UC_X86_REG_ESP, UC_X86_REG_EIP, UC_X86_REG_EFLAGS)
    rng = random.Random(0x4CA458)
    cases = []
    for capacity in (2, 8, 256):
        for initial_seq in (0, 0xFFFFFFFC):
            base, header, records, sp, stop = (0x20000000, 0x20002000,
                                              0x20003000, 0x2001F000, 0x20001000)
            u = Uc(UC_ARCH_X86, UC_MODE_32)
            u.mem_map(base, 0x20000)
            code = payload(header, records, capacity)
            u.mem_write(base, code)
            u.mem_write(header, struct.pack('<III', 0, initial_seq, 0))
            expected = []
            for i in range(capacity * 3 + 1):
                args = [rng.getrandbits(32) for _ in range(7)]
                u.mem_write(sp, struct.pack('<8I', stop, *args))
                regs = {reg: rng.getrandbits(32) for reg in (
                    UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ECX,
                    UC_X86_REG_EDX, UC_X86_REG_ESI, UC_X86_REG_EDI, UC_X86_REG_EBP)}
                for reg, value in regs.items(): u.reg_write(reg, value)
                flags = 0x202 | (0x400 if i % 2 else 0) | (i % 2)
                u.reg_write(UC_X86_REG_EFLAGS, flags)
                u.reg_write(UC_X86_REG_ESP, sp)
                u.emu_start(base, stop, count=200)
                assert u.reg_read(UC_X86_REG_EIP) == stop
                assert u.reg_read(UC_X86_REG_ESP) == sp + 4
                assert u.reg_read(UC_X86_REG_EFLAGS) == flags
                assert all(u.reg_read(reg) == value for reg, value in regs.items())
                assert bytes(u.mem_read(sp + 4, 28)) == struct.pack('<7I', *args)
                expected.append(((initial_seq + i + 1) & 0xFFFFFFFF, *args))
            nxt, seq, retained = struct.unpack('<III', bytes(u.mem_read(header, 12)))
            actual = [struct.unpack('<8I', bytes(u.mem_read(
                records + ((nxt + j) & (capacity - 1)) * 32, 32))) for j in range(retained)]
            assert actual == expected[-capacity:]
            assert seq == expected[-1][0] and retained == capacity
            cases.append(dict(capacity=capacity, initial_sequence=initial_seq,
                              writes=len(expected), retained=retained, passed=True))
    out = Path('log/re_factory_ring_primitive_20261113.json')
    out.write_text(json.dumps(dict(cases=cases, payload_hex=code.hex(),
        limitations=['Synthetic memory only; no hooks or PE installed.',
                     'Single-thread non-reentrant writer, not crash-atomic persistence.',
                     'Sequence wraps modulo 2**32; reader must use slot order and retained count.',
                     'No hook argument capture, lifecycle IDs, first-divergence dump, or event replay yet.']), indent=2) + '\n', encoding='utf-8')
    print(out)


if __name__ == '__main__':
    main()
