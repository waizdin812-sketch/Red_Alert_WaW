"""Synthetic CPU validation of deployed animation and walking command handoff.

Executes original EXE bytes. It does not launch or modify the EXE. Explicit
stubs stand in for interfaces; no game, save/load or networking proof.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import struct
from pathlib import Path

import pefile
import unicorn
from unicorn.x86_const import UC_X86_REG_EAX, UC_X86_REG_ECX, UC_X86_REG_ESP, UC_X86_REG_EIP

from export_infantry_pe_evidence import EXPECTED_SHA256

OBJ, TYPE, TABLE, ANIMS, LOCO, LTAB, CELL = [0x20000000 + i * 0x2000 for i in range(7)]
STUB, STACK, STOP = 0x21000000, 0x30000000, 0x21000F00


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
    image, base = pe.get_memory_mapped_image(), pe.OPTIONAL_HEADER.ImageBase
    pack = lambda value: struct.pack('<I', value & 0xFFFFFFFF)
    rows = []

    def case(name, mode, sequence=28, moving=1, speed=1.0, crawling=0, frame=1, gates=(0, 0, 0), expected=3, expected_2a4=1):
        uc = unicorn.Uc(unicorn.UC_ARCH_X86, unicorn.UC_MODE_32)
        uc.mem_map(base, (max(len(image), pe.OPTIONAL_HEADER.SizeOfImage) + 4095) & ~4095)
        uc.mem_write(base, image)
        uc.mem_map(OBJ, 0x10000)
        uc.mem_map(STUB, 0x1000)
        uc.mem_map(STACK, 0x10000)
        w32 = lambda address, value: uc.mem_write(address, pack(value))
        r32 = lambda address: struct.unpack('<I', bytes(uc.mem_read(address, 4)))[0]
        w32(OBJ, TABLE)
        w32(OBJ + 0x6C0, TYPE)
        w32(OBJ + 0x6C4, sequence)
        w32(OBJ + 0x674, LOCO)
        w32(OBJ + 0x6C, 1)  # skip optional redraw callback in PlayAnim
        w32(OBJ + 0xF8, frame)
        uc.mem_write(OBJ + 0x578, struct.pack('<d', speed))
        uc.mem_write(OBJ + 0x6DB, bytes([crawling]))
        uc.mem_write(OBJ + 0x2A4, b'\x01')
        uc.mem_write(TYPE + 0xEC8, b'\x01')
        w32(TYPE + 0xE3C, ANIMS)
        for index in range(42):
            w32(ANIMS + index * 36 + 4, 1)
            w32(ANIMS + index * 36 + 12, -1)
        w32(LOCO, LTAB)
        w32(LOCO + 8, OBJ)
        uc.mem_write(LOCO + 0x30, bytes([moving if mode == 'animation' else 0]))
        w32(TABLE + 0x558, 0x51D6F0)
        # Use the real small EXE predicates; only environment-heavy interfaces
        # remain stubs. State is still explicitly synthetic.
        w32(LTAB + 0x10, 0x75AB30)
        w32(TABLE + 0x37C, 0x70EFD0)
        w32(TABLE + 0x1D4, 0x70C5B0)
        w32(TABLE + 0x1D8, 0x70C5C0)
        w32(OBJ + 0x504, gates[0])
        uc.mem_write(OBJ + 0x270, bytes(gates[1:]))
        definitions = [(TABLE + 0x54, 0x20, 0, 0, 'Is_In_Air false')]
        names = {}
        for address, offset, value, cleanup, label in definitions:
            w32(address, STUB + offset)
            ret = b'\xc3' if not cleanup else b'\xc2' + struct.pack('<H', cleanup)
            uc.mem_write(STUB + offset, b'\xb8' + pack(value) + ret)
            names[STUB + offset] = label
        esp = STACK + 0x8000
        entry = 0x520AE0 if mode == 'animation' else 0x75ACB0
        args_on_stack = [STOP] if mode == 'animation' else [STOP, LOCO, 256, 512, 0]
        uc.mem_write(esp, b''.join(pack(value) for value in args_on_stack))
        uc.reg_write(UC_X86_REG_ESP, esp)
        uc.reg_write(UC_X86_REG_ECX, OBJ)
        visits, stubs = [], []

        def hook(engine, address, size, unused):
            visits.append(address)
            if address in names:
                stubs.append(names[address])
            if mode == 'animation' and address == 0x520E52:
                engine.emu_stop()
            if mode == 'move_to' and address == 0x565730:
                stubs.append('0x565730 map lookup returns synthetic cell')
                sp = engine.reg_read(UC_X86_REG_ESP)
                return_address = r32(sp)
                engine.reg_write(UC_X86_REG_EAX, CELL)
                engine.reg_write(UC_X86_REG_ESP, sp + 8)
                engine.reg_write(UC_X86_REG_EIP, return_address)

        uc.hook_add(unicorn.UC_HOOK_CODE, hook)
        uc.emu_start(entry, STOP, count=4000, timeout=1000000)
        stop = uc.reg_read(UC_X86_REG_EIP)
        assert stop == (0x520E52 if mode == 'animation' else STOP), hex(stop)
        if mode == 'animation':
            actual = r32(OBJ + 0x6C4)
            # Execute the real deployment predicate on the resulting object.
            uc.mem_write(esp, pack(STOP))
            uc.reg_write(UC_X86_REG_ESP, esp)
            uc.reg_write(UC_X86_REG_ECX, OBJ)
            uc.emu_start(0x5228D0, STOP, count=100)
            predicate = uc.reg_read(UC_X86_REG_EAX)
            assert predicate == int(27 <= expected <= 30)
        else:
            actual = uc.mem_read(LOCO + 0x30, 1)[0]
            predicate = None
            assert r32(OBJ + 0x6C4) == sequence
        assert actual == expected, (name, actual, expected)
        assert uc.mem_read(OBJ + 0x2A4, 1)[0] == expected_2a4
        rows.append({'name': name, 'mode': mode, 'entry': hex(entry),
                     'inputs': {'sequence': sequence, 'moving': moving, 'speed': speed,
                                'crawling': crawling, 'frame': frame, 'gates': gates},
                     'expected': expected, 'actual': actual, 'deployed_predicate_after': predicate,
                     'instance_2a4_after': uc.mem_read(OBJ + 0x2A4, 1)[0],
                     'passed': True, 'stub_calls': stubs, 'executed_addresses': list(map(hex, visits))})

    for seq in (28, 29, 30):
        case(f'deployed_{seq}_moving', 'animation', sequence=seq)
        case(f'deployed_{seq}_stationary', 'animation', sequence=seq, moving=0, expected=28)
    case('deployed_crawling_moving', 'animation', crawling=1, expected=6)
    case('deployed_zero_speed', 'animation', speed=0, expected=28)
    case('deployed_frame_not_finished', 'animation', frame=0, expected=28)
    case('normal_undeploy_completion', 'animation', sequence=31, moving=0, expected=0, expected_2a4=0)
    for seq in (27, 28, 29, 30):
        case(f'move_to_deployed_{seq}', 'move_to', sequence=seq, expected=1)
    for index in range(3):
        gates = tuple(int(i == index) for i in range(3))
        case(f'move_to_gate_{index}', 'move_to', gates=gates, expected=0)

    # Preserve raw tables used by the real indirect jump in animation tests.
    selectors = pe.get_data(0x520F1C - base, 28)
    targets = pe.get_data(0x520EFC - base, 32)
    flags = pe.get_data(0x7EAF7C - base, 42 * 4)
    tables = [{'va': hex(address), 'bytes': data.hex()} for address, data in
              [(0x520F1C, selectors), (0x520EFC, targets), (0x7EAF7C, flags)]]
    result = {'schema': 'infantry-movement-followup-emulation-v1', 'binary_sha256': digest,
              'unicorn_version': unicorn.__version__, 'passed': len(rows), 'failed': 0,
              'cases': rows, 'tables': tables,
              'sequence_dispatch': [{'sequence': i + 11, 'selector': selector,
                                     'target': hex(struct.unpack_from('<I', targets, selector * 4)[0])}
                                    for i, selector in enumerate(selectors)],
              'limitations': ['Synthetic object, type, sequence definitions and virtual interfaces.',
                              'Animation stops before sound/event tail; no game process is launched.',
                              'Move_To cell query is stubbed; route creation and collisions untested.',
                              'No EXE patch, game runtime, save/load, networking or DLL-free patch validation.']}
    with args.output.open('x', encoding='utf-8') as stream:
        json.dump(result, stream, ensure_ascii=False, indent=2)
        stream.write('\n')
    print(json.dumps({'output': str(args.output), 'passed': len(rows), 'failed': 0}))


if __name__ == '__main__':
    main()
