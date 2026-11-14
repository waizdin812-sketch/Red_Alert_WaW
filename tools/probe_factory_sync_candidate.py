"""Execute candidate SYNC prologue and dump with explicit Windows API stubs."""
import argparse
import hashlib
import json
import struct
from itertools import product
from pathlib import Path

import pefile
from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE
from unicorn.x86_const import (UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ECX,
    UC_X86_REG_EDX, UC_X86_REG_ESI, UC_X86_REG_EDI, UC_X86_REG_EBP,
    UC_X86_REG_ESP, UC_X86_REG_EIP, UC_X86_REG_EFLAGS)
from prototype_factory_ring_dump import IAT
from decode_factory_ring import decode


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('candidate', type=Path)
    parser.add_argument('--output', type=Path, default=Path('log/re_factory_sync_candidate_20261113.json'))
    args = parser.parse_args()
    if args.output.exists(): parser.error('Output already exists')
    raw = args.candidate.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    meta = json.loads(args.candidate.with_suffix('.exe.json').read_text(encoding='utf-8'))
    assert meta['candidate_sha256'] == digest and meta['sync_dump']
    original = pefile.PE('gamemd.exe')
    assert hashlib.sha256(Path('gamemd.exe').read_bytes()).hexdigest() == meta['input_sha256']
    p = pefile.PE(data=raw)
    cases = []
    registers = (UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDX,
                 UC_X86_REG_ESI, UC_X86_REG_EDI, UC_X86_REG_EBP, UC_X86_REG_ESP,
                 UC_X86_REG_EFLAGS)
    trigger=meta['sync_dump'].get('trigger','report-entry')
    entry=int(meta['sync_dump']['site'],16)
    has_metadata=bool(meta.get('mismatch_metadata'))
    for mode, flag in product(('success', 'partial', 'create_failure', 'write_failure'),
                              (0,1,255) if trigger=='mismatch-selector' else (0,)):
        states = []
        for patched in (False, True):
            pe = p if patched else original
            u = Uc(UC_ARCH_X86, UC_MODE_32)
            u.mem_map(0x400000, (pe.OPTIONAL_HEADER.SizeOfImage + 4095) & ~4095)
            u.mem_write(0x400000, pe.get_memory_mapped_image())
            u.mem_map(0x20000000, 0x20000)
            sp = 0x2001F004  # exercise actual stack alignment change
            def w(a, v): u.mem_write(a, struct.pack('<I', v))
            def r(a): return struct.unpack('<I', bytes(u.mem_read(a, 4)))[0]
            for index, reg in enumerate(registers[:-2]): u.reg_write(reg, 0x11220000 + index)
            u.reg_write(UC_X86_REG_ESP, sp)
            u.reg_write(UC_X86_REG_EFLAGS, 0x603)
            w(sp, 0x12345678)
            u.mem_write(0xB04880,bytes([flag]))
            if has_metadata:
                u.reg_write(UC_X86_REG_EAX,37)
                u.reg_write(UC_X86_REG_EDX,0x12345678)
                u.reg_write(UC_X86_REG_ESI,0x87654321)
                event=0x8B4204+37*3
                w(0xA8ED84,2500);w(event+3,2468)
                u.mem_write(event,b'\x01\x00\x02')
                u.mem_write(event+13,b'\x03')
            api = {}
            for index, (name, address) in enumerate(IAT.items()):
                pc = 0x20001000 + index * 16
                api[pc] = name; w(address, pc)
            state = dict(error=1234, output=bytearray(), calls=[])
            if patched:
                h, records = (int(meta[key], 16) for key in ('header', 'records'))
                u.mem_write(h, struct.pack('<III', 1, 1, 1))
                u.mem_write(records, struct.pack('<8I', 1, 100, 2, 0x123, 0, 4, 0x567, 0))
            def hook(cpu, pc, size, data):
                if pc not in api: return
                name = api[pc]; stack = cpu.reg_read(UC_X86_REG_ESP)
                n = dict(create=7, write=5, flush=1, close=1, get_error=0,
                         set_error=1, pid=0, ticks=0)[name]
                argv = [r(stack + 4 + 4 * i) for i in range(n)]
                state['calls'].append(name)
                assert not cpu.reg_read(UC_X86_REG_EFLAGS) & 0x400
                value = 1
                if name == 'get_error': value = state['error']
                elif name == 'set_error': state['error'] = argv[0]
                elif name == 'pid': value = 0x12ABCDEF
                elif name == 'ticks': value = 0xFEDCBA98
                elif name == 'create':
                    path = bytes(cpu.mem_read(argv[0], 33)).split(b'\0')[0]
                    assert path == b'WAW_FACTORY_12ABCDEF_FEDCBA98.bin', path
                    assert argv[1:] == [0x40000000, 1, 0, 1, 0x80, 0]
                    value = 0xFFFFFFFF if mode == 'create_failure' else 123
                elif name == 'write':
                    assert argv[0] == 123 and argv[4] == 0
                    count = min(4093, argv[2]) if mode == 'partial' else argv[2]
                    if mode == 'write_failure': count, value = 0, 0
                    w(argv[3], count)
                    state['output'].extend(bytes(cpu.mem_read(argv[1], count)))
                elif name in ('close', 'flush'): assert argv == [123]
                if name != 'set_error': state['error'] = 999
                for reg in (UC_X86_REG_ECX, UC_X86_REG_EDX): cpu.reg_write(reg, 0xDEADBEEF)
                cpu.reg_write(UC_X86_REG_EAX, value)
                cpu.reg_write(UC_X86_REG_EFLAGS, 0x202)
                cpu.reg_write(UC_X86_REG_EIP, r(stack))
                cpu.reg_write(UC_X86_REG_ESP, stack + 4 + 4 * n)
            u.hook_add(UC_HOOK_CODE, hook)
            target=(0x64CCA3 if flag==0 else 0x64CC6A) if trigger=='mismatch-selector' else entry+6
            u.emu_start(0x64C6F0 if has_metadata else entry, target, count=20000)
            assert u.reg_read(UC_X86_REG_EIP) == target
            assert state['error'] == 1234
            states.append([u.reg_read(reg) for reg in registers])
            if patched:
                assert state['calls'].count('close') == (mode != 'create_failure')
                if mode in ('success', 'partial'):
                    output = bytes(state['output'])
                    assert len(output) == meta['sync_dump']['length']
                    magic, version, cap, width, hoff, roff, total, source = struct.unpack('<8s6I32s', output[:64])
                    assert (magic, version, cap, width, hoff, total) == (b'WAWFRNG\0', 2 if has_metadata else 1, 4096, 32, 64, len(output))
                    assert source.hex() == meta['input_sha256']
                    assert struct.unpack_from('<III', output, hoff) == (1, 1, 1)
                    assert struct.unpack_from('<8I', output, roff) == (1, 100, 2, 0x123, 0, 4, 0x567, 0)
                    decoded = decode(output)
                    if has_metadata:
                        m=decoded['first_mismatch']
                        assert (m['local_crc'],m['remote_crc'],m['frame'],m['event_frame'],
                                m['sender'],m['event_type'],m['delay'],m['source_frame'],
                                m['raw_enable_mp_sync_debug'])==(0x12345678,0x87654321,2500,2468,2,1,3,2465,flag)
                    assert decoded['retained'] == 1
                    assert decoded['records'][0]['operation'] == 'abandon-entry'
                else: assert not state['output']
                cases.append(dict(mode=mode, flag=flag, target=hex(target),
                                  bytes_exported=len(state['output']), calls=state['calls']))
        assert states[0] == states[1], mode
    out = args.output
    result=dict(candidate_sha256=digest, trigger=trigger,cases=cases, limitations=[
        'Candidate PE machine code executed, Windows file APIs explicitly stubbed.',
        'No actual filesystem write, game run, Syringe injection or multiplayer test.',
        'Dump at selected diagnostic entry, not proof this is the first simulation divergence.',
        'PID/tick filename collisions fail safely with CREATE_NEW; no retry yet.'])
    with out.open('x',encoding='utf-8') as stream: json.dump(result,stream,indent=2)
    print(out)


if __name__ == '__main__':
    main()
