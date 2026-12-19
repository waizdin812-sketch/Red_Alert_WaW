"""EXE-internal synchronous dump primitive using existing kernel32 IAT entries.

Experimental first-file-only CREATE_NEW output, preserving registers, flags and
thread LastError. No new imports or DLL injection; existing Windows APIs only.
"""
import json
import struct
from pathlib import Path

IAT = dict(create=0x7E11BC, write=0x7E11A0, flush=0x7E12C4,
           close=0x7E11E0, get_error=0x7E1200, set_error=0x7E12B4,
           pid=0x7E12E8, ticks=0x7E1138)


def payload(address, filename, buffer, length, written, unique_name=False, iat=None):
    code = bytearray()
    labels, jumps = {}, []
    def emit(b): code.extend(b)
    def d(v): return struct.pack('<I', v)
    imports = IAT if iat is None else iat
    def call(name): emit(b'\xff\x15' + d(imports[name]))
    def branch(op, name):
        emit(op); jumps.append((len(code), name)); emit(bytes(4))
    emit(b'\x9c\x60\xfc')  # save flags/registers; clear DF for Windows ABI
    call('get_error'); emit(b'\x50')  # save caller's LastError on stack
    if unique_name:
        # Template: WAW_FACTORY_00000000_00000000.bin (PID, GetTickCount).
        # Unrolled conversion avoids CRT formatting and preserves the source in EDX.
        for api, offset in (('pid', 12), ('ticks', 21)):
            call(api); emit(b'\x89\xc2')
            for index, shift in enumerate(range(28, -1, -4)):
                emit(b'\x89\xd0\xc1\xe8' + bytes([shift]) + b'\x24\x0f\x3c\x09\x76\x02\x04\x07\x04\x30')
                emit(b'\xa2' + d(filename + offset + index))
    # CreateFileA(filename, GENERIC_WRITE, FILE_SHARE_READ, 0, CREATE_NEW, NORMAL, 0)
    for value in (0, 0x80, 1, 0, 1, 0x40000000, filename): emit(b'\x68' + d(value))
    call('create'); emit(b'\x83\xf8\xff'); branch(b'\x0f\x84', 'restore')
    emit(b'\x89\xc3\xbe' + d(buffer) + b'\xbf' + d(length))
    labels['write'] = len(code)
    emit(b'\xc7\x05' + d(written) + d(0))
    emit(b'\x6a\x00\x68' + d(written) + b'\x57\x56\x53')
    call('write'); emit(b'\x85\xc0'); branch(b'\x0f\x84', 'close')
    emit(b'\xa1' + d(written) + b'\x85\xc0'); branch(b'\x0f\x84', 'close')
    emit(b'\x39\xf8'); branch(b'\x0f\x87', 'close')  # reject over-reported count
    emit(b'\x01\xc6\x29\xc7'); branch(b'\x0f\x85', 'write')
    emit(b'\x53'); call('flush')
    labels['close'] = len(code)
    emit(b'\x53'); call('close')
    labels['restore'] = len(code)
    # Saved error is already in argument position for stdcall SetLastError.
    call('set_error'); emit(b'\x61\x9d\xc3')
    for offset, name in jumps:
        struct.pack_into('<i', code, offset, labels[name] - offset - 4)
    return bytes(code)


def main():
    from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE
    from unicorn.x86_const import (UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ECX,
        UC_X86_REG_EDX, UC_X86_REG_ESI, UC_X86_REG_EDI, UC_X86_REG_EBP,
        UC_X86_REG_ESP, UC_X86_REG_EIP, UC_X86_REG_EFLAGS)
    cases = []
    for mode in ('success', 'partial', 'create_failure', 'write_failure', 'zero_write', 'flush_failure'):
        u = Uc(UC_ARCH_X86, UC_MODE_32)
        u.mem_map(0x7E0000, 0x20000)
        u.mem_map(0x20000000, 0x20000)
        entry, filename, buffer, written, sp, stop = (0x20000000, 0x20002000,
            0x20003000, 0x20005000, 0x2001F000, 0x20001000)
        data = bytes(range(256)) * 3
        u.mem_write(buffer, data)
        u.mem_write(filename, b'WAW_FACTORY_FIRST.bin\0')
        u.mem_write(entry, payload(entry, filename, buffer, len(data), written))
        def w(a, v): u.mem_write(a, struct.pack('<I', v))
        def r(a): return struct.unpack('<I', bytes(u.mem_read(a, 4)))[0]
        stubs = {}
        for index, (name, iat) in enumerate(IAT.items()):
            pc = 0x20006000 + index * 16
            stubs[pc] = name; w(iat, pc)
        saved = {reg: 0x12000000 + i for i, reg in enumerate((UC_X86_REG_EAX,
            UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDX,
            UC_X86_REG_ESI, UC_X86_REG_EDI, UC_X86_REG_EBP))}
        for reg, value in saved.items(): u.reg_write(reg, value)
        u.reg_write(UC_X86_REG_ESP, sp); w(sp, stop)
        u.reg_write(UC_X86_REG_EFLAGS, 0x603)
        state = dict(error=4321, output=bytearray(), calls=[])
        def hook(cpu, pc, size, opaque):
            if pc not in stubs: return
            name = stubs[pc]; stack = cpu.reg_read(UC_X86_REG_ESP)
            assert not cpu.reg_read(UC_X86_REG_EFLAGS) & 0x400
            args = [r(stack + 4 + 4 * i) for i in range(dict(
                create=7, write=5, flush=1, close=1, get_error=0, set_error=1, pid=0, ticks=0)[name])]
            state['calls'].append(name)
            value = 1
            if name == 'get_error': value = state['error']
            elif name == 'set_error': state['error'] = args[0]
            elif name == 'create':
                assert args == [filename, 0x40000000, 1, 0, 1, 0x80, 0]
                value = 0xFFFFFFFF if mode == 'create_failure' else 123
                state['error'] = 5
            elif name == 'write':
                assert args[0] == 123 and args[3] == written and args[4] == 0
                count = min(args[2], 73) if mode == 'partial' else args[2]
                if mode in ('write_failure', 'zero_write'): count = 0
                if mode == 'write_failure': value = 0
                w(written, count)
                state['output'].extend(bytes(cpu.mem_read(args[1], count)))
                state['error'] = 112
            elif name in ('flush', 'close'):
                assert args == [123]
                if name == 'flush' and mode == 'flush_failure': value = 0
                state['error'] = 6
            cpu.reg_write(UC_X86_REG_EAX, value)
            cpu.reg_write(UC_X86_REG_ECX, 0xDEADBEEF)
            cpu.reg_write(UC_X86_REG_EDX, 0xBAD0BAD0)
            cpu.reg_write(UC_X86_REG_EFLAGS, 0x202)
            cpu.reg_write(UC_X86_REG_EIP, r(stack))
            cpu.reg_write(UC_X86_REG_ESP, stack + 4 + len(args) * 4)
        u.hook_add(UC_HOOK_CODE, hook)
        u.emu_start(entry, stop, count=5000)
        assert u.reg_read(UC_X86_REG_EIP) == stop
        assert all(u.reg_read(reg) == value for reg, value in saved.items())
        assert u.reg_read(UC_X86_REG_ESP) == sp + 4 and u.reg_read(UC_X86_REG_EFLAGS) == 0x603
        assert state['error'] == 4321
        if mode in ('success', 'partial', 'flush_failure'): assert state['output'] == data
        else: assert not state['output']
        assert state['calls'].count('close') == (mode != 'create_failure')
        cases.append(dict(mode=mode, bytes_written=len(state['output']), calls=state['calls'], passed=True))
    out = Path('log/re_factory_ring_dump_20261113.json')
    out.write_text(json.dumps(dict(cases=cases, limitations=[
        'Windows APIs stubbed; not actual filesystem or loader validation.',
        'Fixed CREATE_NEW filename captures only when no file exists; deployment naming unresolved.',
        'No result status or error reporting yet; partial files possible on failure.',
        'Not integrated into SYNC or PE candidate.']), indent=2) + '\n', encoding='utf-8')
    print(out)


if __name__ == '__main__':
    main()
