"""Execute current factory constructor and diagnostic entry in an isolated CPU."""
import argparse
import hashlib
import json
import struct
from pathlib import Path
import pefile
from unicorn import Uc, UcError, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE, UC_HOOK_MEM_INVALID
from unicorn.x86_const import *
from export_infantry_pe_evidence import EXPECTED_SHA256

def main():
    p = argparse.ArgumentParser()
    p.add_argument('--output', type=Path, required=True)
    a = p.parse_args()
    if a.output.exists(): p.error('Refusing overwrite')
    raw = Path('gamemd.exe').read_bytes()
    sha = hashlib.sha256(raw).hexdigest()
    assert sha == EXPECTED_SHA256
    pe = pefile.PE(data=raw, fast_load=True)
    image = pe.get_memory_mapped_image()
    cases = []
    for fill, mode in ((0x55, 'constructor'), (0xAA, 'constructor'),
                       (0x55, 'original_completion'), (0x55, 'patched_early_exit')):
        u = Uc(UC_ARCH_X86, UC_MODE_32)
        base = pe.OPTIONAL_HEADER.ImageBase
        u.mem_map(base, (max(len(image), pe.OPTIONAL_HEADER.SizeOfImage)+4095)&~4095)
        u.mem_write(base, image)
        u.mem_map(0x20000000, 0x10000)
        u.mem_map(0x30000000, 0x10000)
        obj, stack, stop = 0x20001000, 0x30008000, 0x2000F000
        u.mem_write(obj, bytes([fill])*0x80)
        def w(addr, val): u.mem_write(addr, struct.pack('<I', val & 0xffffffff))
        def r(addr): return struct.unpack('<I', bytes(u.mem_read(addr, 4)))[0]
        # Preallocated vectors avoid unrelated reallocation implementations.
        for vector, array in ((0xA83E30, 0x20002000), (0xB0F720, 0x20003000)):
            w(vector+4, array); w(vector+8, 8); w(vector+0x10, 0)
        w(0xA8ED84, 100)
        w(stack, stop)
        u.reg_write(UC_X86_REG_ESP, stack)
        u.reg_write(UC_X86_REG_ECX, obj)
        calls, messages, invalid, completion_calls = [], [], [], []
        def hook(engine, addr, size, data):
            if addr == 0x4CA1A0: completion_calls.append(hex(addr))
            if addr == stop: engine.emu_stop(); return
            if addr not in (0x410170, 0x410230, 0x4068E0): return
            esp = engine.reg_read(UC_X86_REG_ESP)
            calls.append(hex(addr))
            if addr == 0x4068E0:
                ptr = r(esp+4)
                text = bytes(engine.mem_read(ptr, 160)).split(b'\0', 1)[0].decode('ascii')
                messages.append({'format': text, 'value': r(esp+8)})
            engine.reg_write(UC_X86_REG_EIP, r(esp))
            engine.reg_write(UC_X86_REG_ESP, esp + (8 if addr == 0x410230 else 4))
        def fault(engine, access, addr, size, val, data):
            invalid.append({'eip': hex(engine.reg_read(UC_X86_REG_EIP)), 'address': hex(addr), 'size': size})
            return False
        u.hook_add(UC_HOOK_CODE, hook)
        u.hook_add(UC_HOOK_MEM_INVALID, fault)
        u.emu_start(0x4C98B0, stop, count=1000)
        assert u.reg_read(UC_X86_REG_EIP) == stop and not invalid
        assert r(obj+0x58) == 0 and r(obj) == 0x7E88D0
        assert r(0xA83E40) == 1 and r(0x20002000) == obj
        assert r(0xB0F730) == 1 and r(0x20003000) == obj
        if mode != 'constructor':
            # A completed factory with a live object and progress 54.
            w(obj+0x58, 0x20005000); w(obj+0x24, 0x36)
            w(stack, stop)
            u.reg_write(UC_X86_REG_ESP, stack)
            u.reg_write(UC_X86_REG_EBX, obj)
            u.reg_write(UC_X86_REG_ESI, 0)
            if mode == 'original_completion':
                # Restore original CALL only inside this emulator.
                u.mem_write(0x4FB64B, bytes.fromhex('E8 50 EB FC FF'))
            u.emu_start(0x4FB649, 0x4FB650, count=1000)
            assert u.reg_read(UC_X86_REG_EIP) == 0x4FB650
            assert u.reg_read(UC_X86_REG_ESP) == stack
            assert completion_calls == ['0x4ca1a0']
            assert r(obj+0x58) == 0
            assert r(0xA83E40) == 1 and r(0x20002000) == obj
        # Use the constructed object's actual virtual report target.
        entry = r(r(obj)+0x34)
        assert entry == 0x4CA430
        w(stack, stop); w(stack+4, 0x20004000)
        u.reg_write(UC_X86_REG_ESP, stack); u.reg_write(UC_X86_REG_ECX, obj)
        error = None
        try: u.emu_start(entry, stop, count=1000)
        except UcError as exc: error = str(exc)
        assert invalid == [{'eip': '0x4ca458', 'address': '0x0', 'size': 4}]
        assert len(messages) == 2 and messages[1]['value'] == 0
        cases.append({'initial_fill': hex(fill), 'mode': mode, 'completion_calls': completion_calls,
                      'registered_in_factory_array': True,
                      'constructor_object_pointer': hex(r(obj+0x58)), 'report_entry': hex(entry),
                      'diagnostic_messages': messages, 'invalid_reads': invalid, 'error': error,
                      'stubbed_calls': calls, 'passed': True})
    result = {'binary_sha256': sha, 'producer_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
              'cases': cases, 'limitations': ['Base constructor 410170, registration helper 410230 and logger 4068E0 are stubbed.',
              'Vectors use synthetic preallocated buffers; real factory constructor and virtual target bytes execute.',
              'Patched comparison uses null ESI to take early exit after real CompletedProduction; enabled passenger path is not tested here.',
              'Reproduces crash from constructor-produced null, not initial multiplayer desync or whole-game runtime.']}
    with a.output.open('x', encoding='utf-8') as f: json.dump(result, f, indent=2)
    print(json.dumps({'passed': len(cases), 'output': str(a.output)}))

if __name__ == '__main__': main()
