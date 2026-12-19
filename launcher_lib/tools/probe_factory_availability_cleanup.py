"""Execute real House queue-pruning code; virtual lookup/destruction are stubs."""
import hashlib
import json
import struct
from pathlib import Path

import pefile
from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE
from unicorn.x86_const import UC_X86_REG_ESP, UC_X86_REG_EAX, UC_X86_REG_ECX, UC_X86_REG_EIP


def main():
    raw = Path('gamemd.exe').read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    assert digest == '0dfbfdcb8404f5c43f8689c600f6231adf133399b7d7601d37dda26405a5edba'
    mapped = pefile.PE(data=raw).get_memory_mapped_image()
    cases = []
    for count in (0, 1, 2, 10):
        u = Uc(UC_ARCH_X86, UC_MODE_32)
        u.mem_map(0x400000, (len(mapped) + 4095) & ~4095)
        u.mem_write(0x400000, mapped)
        u.mem_map(0x20000000, 0x40000)
        fac, typ, queue, house = 0x20001000, 0x20003000, 0x20005000, 0x20008000
        vt, lookup, destroy, stack, stop = (0x20020000, 0x20021000,
                                           0x20022000, 0x20030000, 0x2003F000)
        def w(a, v): u.mem_write(a, struct.pack('<I', v & 0xFFFFFFFF))
        def r(a): return struct.unpack('<I', bytes(u.mem_read(a, 4)))[0]
        def ret(value, args):
            sp = u.reg_read(UC_X86_REG_ESP)
            u.reg_write(UC_X86_REG_EAX, value)
            u.reg_write(UC_X86_REG_EIP, r(sp))
            u.reg_write(UC_X86_REG_ESP, sp + 4 + args)
        w(fac, vt)
        w(typ, vt)
        w(vt + 0x94, lookup)
        w(vt + 0x20, destroy)
        w(fac + 0x44, queue)
        w(fac + 0x50, count)
        w(house + 0x53B0, fac)
        for i in range(count): w(queue + 4 * i, typ)
        for i, value in enumerate((stop, 16, 0, 0)): w(stack + i * 4, value)
        u.reg_write(UC_X86_REG_ESP, stack)
        u.reg_write(UC_X86_REG_ECX, house)
        calls = []
        def hook(cpu, pc, size, data):
            if pc == lookup:
                sp = cpu.reg_read(UC_X86_REG_ESP)
                args = [r(sp + 4 + i * 4) for i in range(4)]
                assert args == [1, 0, 1, house]
                calls.append({'kind': 'lookup_stub', 'args': args})
                ret(0, 16)
            elif pc == destroy:
                assert cpu.reg_read(UC_X86_REG_ECX) == fac
                assert r(fac + 0x58) == 0 and r(fac + 0x50) == 0
                calls.append({'kind': 'destructor_stub'})
                ret(0, 4)
        u.hook_add(UC_HOOK_CODE, hook)
        u.emu_start(0x509140, stop, count=10000)
        assert u.reg_read(UC_X86_REG_EIP) == stop
        assert sum(c['kind'] == 'lookup_stub' for c in calls) == count
        assert sum(c['kind'] == 'destructor_stub' for c in calls) == 1
        assert r(fac + 0x50) == 0
        cases.append({'queue_before': count, 'queue_after': 0, 'calls': calls})
    output = Path('log/re_factory_availability_cleanup_20261113.json')
    output.write_text(json.dumps({'sha256': digest, 'cases': cases,
        'limitations': ['Synthetic House/Factory/type; current product starts null.',
                        'FindFactory returns zero through a stub; destructor invocation recorded but destructor not executed.',
                        'Actual queue pruning and final empty check executed; not a full game or network reproduction.']}, indent=2) + '\n', encoding='utf-8')
    print(output)


if __name__ == '__main__':
    main()
