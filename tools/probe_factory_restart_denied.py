"""Controlled CPU replay: real queue restart and empty-building-list lookup."""
import hashlib
import argparse
import json
import struct
from pathlib import Path
import pefile
from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE
from unicorn.x86_const import UC_X86_REG_ESP, UC_X86_REG_EAX, UC_X86_REG_ECX, UC_X86_REG_EIP


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--candidate', type=Path)
    args = parser.parse_args()
    raw = Path('gamemd.exe').read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    assert digest == '0dfbfdcb8404f5c43f8689c600f6231adf133399b7d7601d37dda26405a5edba'
    pe = pefile.PE(data=raw)
    meta = None
    if args.candidate:
        candidate = args.candidate.read_bytes()
        meta = json.loads(args.candidate.with_suffix('.exe.json').read_text(encoding='utf-8'))
        assert meta['input_sha256'] == digest
        assert hashlib.sha256(candidate).hexdigest() == meta['candidate_sha256']
        assert any(h['kind'] == 5 for h in meta['hooks'])
        pe = pefile.PE(data=candidate)
    mapped = pe.get_memory_mapped_image()
    cases = []
    for count in (1, 2):
        u = Uc(UC_ARCH_X86, UC_MODE_32)
        u.mem_map(0x400000, (max(len(mapped), pe.OPTIONAL_HEADER.SizeOfImage) + 4095) & ~4095)
        u.mem_write(0x400000, mapped)
        u.mem_map(0x20000000, 0x40000)
        fac, typ, queue, house, stack, stop = (0x20001000, 0x20003000,
            0x20005000, 0x20008000, 0x20030000, 0x2003F000)
        def w(a, v): u.mem_write(a, struct.pack('<I', v & 0xFFFFFFFF))
        def r(a): return struct.unpack('<I', bytes(u.mem_read(a, 4)))[0]
        def ret(value, args=0):
            sp = u.reg_read(UC_X86_REG_ESP)
            u.reg_write(UC_X86_REG_EAX, value)
            u.reg_write(UC_X86_REG_EIP, r(sp))
            u.reg_write(UC_X86_REG_ESP, sp + 4 + args)
        w(fac + 0x44, queue)
        w(fac + 0x50, count)
        w(fac + 0x6C, house)
        w(typ, 0x7EB610)
        w(typ + 0xDF8, 7)
        for i in range(count): w(queue + i * 4, typ)
        w(stack, stop)
        u.reg_write(UC_X86_REG_ESP, stack)
        u.reg_write(UC_X86_REG_ECX, fac)
        calls = []
        def hook(cpu, pc, size, data):
            if pc == 0x5007A0:
                calls.append('house preparation stub'); ret(0, 16)
            elif pc == 0x48DCD0:
                calls.append('type lookup stub'); ret(typ)
            elif pc == 0x5F790D:
                calls.append('GetOwners mask stub; real FindFactory with House.Buildings.Count=0')
                cpu.reg_write(UC_X86_REG_EAX, 1)
                cpu.reg_write(UC_X86_REG_EIP, 0x5F7910)
            elif pc == 0x4068E0:
                calls.append('logger stub'); ret(0)
        u.hook_add(UC_HOOK_CODE, hook)
        u.emu_start(0x4CA5A0, stop, count=5000)
        result = {'queue_before': count, 'queue_after': r(fac + 0x50),
                  'object_after': r(fac + 0x58), 'return_value': u.reg_read(UC_X86_REG_EAX),
                  'end': hex(u.reg_read(UC_X86_REG_EIP)), 'stubs': calls}
        assert result['queue_after'] == count - 1 and result['object_after'] == 0
        assert result['return_value'] == 3 and result['end'] == hex(stop)
        if meta:
            header, records = (int(meta[k], 16) for k in ('header', 'records'))
            assert tuple(r(header + i * 4) for i in range(3)) == (2, 2, 2)
            rows = [struct.unpack('<8I', bytes(u.mem_read(records + i * 32, 32))) for i in range(2)]
            assert rows[0][0] == 1 and rows[0][2:6] == (1, fac, 0, count)
            assert rows[1][0] == 2 and rows[1][2:6] == (5, fac, 0, count - 1)
            assert rows[0][6] == stop and rows[1][6:] == (stop, 3)
            result['ring_records'] = rows
        cases.append(result)
    output = Path('log/re_factory_restart_recorded_20261113.json' if meta else 'log/re_factory_restart_empty_buildings_20261113.json')
    output.write_text(json.dumps({'sha256': digest, 'candidate_sha256': meta['candidate_sha256'] if meta else None, 'cases': cases,
        'limitations': ['Synthetic objects and empty House building list; not a game reproduction.',
                        'House preparation, type lookup, GetOwners, and logger stubbed; real FindFactory, queue removal and rejection return chain executed.',
                        'Factory registry, event queue, and multiplayer not executed; no NP2 causality established.']}, indent=2) + '\n', encoding='utf-8')
    print(output)


if __name__ == '__main__':
    main()
