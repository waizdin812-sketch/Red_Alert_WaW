"""Run scoped current-PE ammo/init/raw-stream slices with declared stubs.

Use conda run -n waw2. This is not a running game or a saved-game test.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import struct
from pathlib import Path

import pefile
import unicorn
from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE
from unicorn.x86_const import UC_X86_REG_EAX, UC_X86_REG_ECX, UC_X86_REG_ESI, UC_X86_REG_ESP, UC_X86_REG_EIP

from export_infantry_pe_evidence import EXPECTED_SHA256

OBJECT, TYPE, STREAM, STREAM_VTABLE = 0x20000000, 0x20002000, 0x20004000, 0x20005000
STUB_READ, STUB_WRITE, STOP, STACK = 0x21000000, 0x21000020, 0x21000F00, 0x30000000


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Refusing to overwrite evidence')
    raw = Path('gamemd.exe').read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    assert digest == EXPECTED_SHA256
    pe = pefile.PE(data=raw, fast_load=True)
    base, image = pe.OPTIONAL_HEADER.ImageBase, pe.get_memory_mapped_image()
    rows = []

    def machine():
        uc = Uc(UC_ARCH_X86, UC_MODE_32)
        uc.mem_map(base, (max(len(image), pe.OPTIONAL_HEADER.SizeOfImage) + 4095) & ~4095)
        uc.mem_write(base, image)
        for addr, size in ((OBJECT, 0x10000), (STUB_READ, 0x1000), (STACK, 0x10000)):
            uc.mem_map(addr, size)
        w = lambda address, value: uc.mem_write(address, struct.pack('<I', value & 0xFFFFFFFF))
        r = lambda address: struct.unpack('<I', bytes(uc.mem_read(address, 4)))[0]
        w(OBJECT, 0x7EB058)  # Actual Infantry vtable; no virtual getter replacement.
        w(OBJECT + 0x6C0, TYPE)
        w(TYPE + 0x684, 4)
        w(TYPE + 0x698, 10)
        w(TYPE + 0x69C, 25)
        w(TYPE + 0x6A0, 0)
        w(STREAM, STREAM_VTABLE)
        w(STREAM_VTABLE + 0xC, STUB_READ)
        w(STREAM_VTABLE + 0x10, STUB_WRITE)
        return uc, w, r

    def run(uc, entry, params=(), stops=(), stub=None, this=OBJECT):
        stack = STACK + 0x8000
        uc.mem_write(stack, struct.pack('<' + 'I' * (1 + len(params)), STOP, *params))
        uc.reg_write(UC_X86_REG_ESP, stack)
        uc.reg_write(UC_X86_REG_ECX, this)
        uc.reg_write(UC_X86_REG_ESI, OBJECT)
        visited, stub_calls = [], []

        def return_stub(address, pop_args, result=0):
            esp = uc.reg_read(UC_X86_REG_ESP)
            target = struct.unpack('<I', bytes(uc.mem_read(esp, 4)))[0]
            stub_calls.append({'va': hex(address), 'argument_bytes': pop_args})
            uc.reg_write(UC_X86_REG_EAX, result)
            uc.reg_write(UC_X86_REG_ESP, esp + 4 + pop_args)
            uc.reg_write(UC_X86_REG_EIP, target)

        def hook(engine, address, size, _):
            visited.append(address)
            if address in stops:
                engine.emu_stop()
            elif address == 0x4D3780:
                # Mark/redraw is outside the helper's ammo arithmetic scope.
                return_stub(address, 4, 1)
            elif stub:
                stub(address, return_stub)

        handle = uc.hook_add(UC_HOOK_CODE, hook)
        try:
            uc.emu_start(entry, STOP, timeout=1_000_000, count=3000)
        finally:
            uc.hook_del(handle)
        end = uc.reg_read(UC_X86_REG_EIP)
        assert end == STOP or end in stops, hex(end)
        return {'entry': hex(entry), 'stop': hex(end), 'stub_calls': stub_calls,
                'executed_addresses': [hex(a) for a in visited]}

    def record(name, state, actual, expected, runs, limitations):
        ok = all(actual[k] == v for k, v in expected.items())
        rows.append({'name': name, 'state': state, 'actual': actual, 'expected': expected,
                     'passed': ok, 'runs': runs, 'limitations': limitations})
        assert ok, rows[-1]

    for initial, capacity, expected in [(-1, 6, 6), (0, 6, 0), (2, 6, 2),
                                         (-1, -1, -1), (9, 6, 9), (-2, 6, -2)]:
        uc, w, r = machine()
        w(TYPE + 0x680, initial)
        w(TYPE + 0x684, capacity)
        trace = run(uc, 0x517D51, stops=(0x517D8C,))
        value = r(OBJECT + 0x2FC)
        value = value if value < 0x80000000 else value - 0x100000000
        record(f'initial_{initial}_capacity_{capacity}', {'initial': initial, 'capacity': capacity},
               {'ammo': value}, {'ammo': expected}, [trace],
               ['Initialization tail only; no constructor, rules parser or game process.'])

    for manual in (0, 1):
        uc, w, r = machine()
        uc.mem_write(TYPE + 0xD24, bytes([manual]))
        w(OBJECT + 0x2FC, 0)
        w(0xA8ED84, 100)
        traces = [run(uc, 0x6FB080)]
        snapshots = []
        for frame in (124, 125, 134, 135, 145, 155, 165):
            w(0xA8ED84, frame)
            traces.append(run(uc, 0x6FB010))
            snapshots.append({'frame': frame, 'ammo': r(OBJECT + 0x2FC),
                              'timer_start': r(OBJECT + 0x1FC), 'duration': r(OBJECT + 0x204)})
        record(f'native_helpers_manual_{manual}', {'manual_reload': manual},
               {'ammo_sequence': [s['ammo'] for s in snapshots], 'snapshots': snapshots},
               {'ammo_sequence': [0, 1, 1, 2, 3, 4, 4]}, traces,
               ['Helpers are explicitly invoked by the harness, not by Infantry update.',
                'Only Mark/redraw virtual callback is stubbed; real type getter dispatch executes.',
                'ManualReload is intentionally not enforced by these helper bodies.'])

    uc, w, r = machine()
    w(OBJECT + 0x2FC, 0)
    w(OBJECT + 0x1FC, 100)
    w(OBJECT + 0x204, 0)
    w(0xA8ED84, 100)
    trace = run(uc, 0x6FB010)
    record('zero_duration_first_tick', {'ammo': 0, 'timer_start': 100, 'duration': 0, 'frame': 100},
           {'ammo': r(OBJECT + 0x2FC), 'duration': r(OBJECT + 0x204)},
           {'ammo': 1, 'duration': 10}, [trace],
           ['Explains why a new automatic-tick hook also needs timer arming policy.'])

    uc, w, r = machine()
    field_values = {0x140: 2, 0x144: 65, 0x1FC: 900, 0x200: 17, 0x204: 25, 0x2FC: 3,
                    0x6C4: 28, 0x6D4: 10}
    for offset, value in field_values.items():
        w(OBJECT + offset, value)
    writes, reads = [], []
    stream = bytearray()
    cursor = 0

    def stream_stub(address, finish):
        nonlocal cursor
        if address == 0x6CF2C0:
            finish(address, 12)  # Explicitly synthetic swizzle registration.
        elif address in (STUB_READ, STUB_WRITE):
            esp = uc.reg_read(UC_X86_REG_ESP)
            owner, buffer, count, done = struct.unpack('<4I', bytes(uc.mem_read(esp + 4, 16)))
            assert owner == STREAM
            item = {'buffer': hex(buffer), 'bytes': count}
            if address == STUB_WRITE:
                stream.extend(uc.mem_read(buffer, count))
                writes.append(item)
            else:
                assert cursor + count <= len(stream)
                uc.mem_write(buffer, bytes(stream[cursor:cursor + count]))
                cursor += count
                reads.append(item)
            if done:
                w(done, count)
            finish(address, 16)

    traces = [run(uc, 0x410320, (OBJECT, STREAM, 0), stub=stream_stub)]
    for offset in field_values:
        w(OBJECT + offset, 0xDEADBEEF)
    w(OBJECT + 0x1C, 77)
    traces.append(run(uc, 0x410380, (OBJECT, STREAM), stub=stream_stub))
    expected_fields = {hex(k): v for k, v in field_values.items()}
    actual = {'fields': {hex(k): r(OBJECT + k) for k in field_values},
              'write_lengths': [i['bytes'] for i in writes],
              'read_lengths': [i['bytes'] for i in reads], 'retained_refcount': r(OBJECT + 0x1C)}
    record('raw_object_stream_roundtrip', {'fields': expected_fields}, actual,
           {'fields': expected_fields, 'write_lengths': [4, 0x6F0], 'read_lengths': [4, 0x6F0],
            'retained_refcount': 77}, traces,
           ['Actual Abstract raw serialization bodies and actual Infantry Size virtual method.',
            'Synthetic in-memory IStream and swizzle-registration stub; no saved-game file.',
            'Outer Infantry/Foot/Techno load fixups and reconstruction are not executed.'])
    result = {'schema': 'infantry-reload-followup-emulation-v1', 'binary_sha256': digest,
              'unicorn_version': unicorn.__version__, 'cases': rows,
              'passed': sum(row['passed'] for row in rows), 'total': len(rows),
              'game_runtime_validated': False, 'feature_patch_written': False}
    with args.output.open('x', encoding='utf-8') as output:
        json.dump(result, output, ensure_ascii=False, indent=2)
        output.write('\n')
    print(json.dumps({'output': str(args.output), 'passed': result['passed'], 'total': len(rows)}))


if __name__ == '__main__':
    main()
