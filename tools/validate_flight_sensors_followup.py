"""Exercise current PE sensor routines with explicit synthetic objects and map.

This is local CPU emulation, not an in-game observation or an executable patch.
Only type/coordinate virtual methods are stubbed; selected map, count and
air-tracker instructions execute unchanged from the current PE.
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
from unicorn.x86_const import (UC_X86_REG_EAX, UC_X86_REG_ECX, UC_X86_REG_ESP,
                              UC_X86_REG_EIP, UC_X86_REG_ESI, UC_X86_REG_EDI)

from export_infantry_pe_evidence import EXPECTED_SHA256

OBJ, TYPE, VT, HOUSE, LOCO = 0x20000000, 0x20002000, 0x20004000, 0x20006000, 0x20008000
STUB, STACK, ARRAY, CELLS = 0x21000000, 0x30000000, 0x22000000, 0x23000000
STOP = STUB + 0xF00
P = lambda value: struct.pack('<I', value & 0xFFFFFFFF)
CELL = lambda x, y: struct.pack('<hh', x, y)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        raise ValueError('Refusing to overwrite evidence')
    raw = Path('gamemd.exe').read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    assert digest == EXPECTED_SHA256
    pe = pefile.PE(data=raw, fast_load=True)
    image = pe.get_memory_mapped_image()
    uc = Uc(UC_ARCH_X86, UC_MODE_32)
    uc.mem_map(pe.OPTIONAL_HEADER.ImageBase, (max(len(image), pe.OPTIONAL_HEADER.SizeOfImage) + 4095) & ~4095)
    uc.mem_write(pe.OPTIONAL_HEADER.ImageBase, image)
    for address, size in [(OBJ, 0x10000), (STUB, 0x1000), (STACK, 0x10000), (ARRAY, 0x100000), (CELLS, 0x100000)]:
        uc.mem_map(address, size)
    def write32(address, value):
        uc.mem_write(address, P(value))
    def read32(address):
        return struct.unpack('<I', bytes(uc.mem_read(address, 4)))[0]
    def word(address):
        return struct.unpack('<H', bytes(uc.mem_read(address, 2)))[0]
    write32(OBJ, VT)
    write32(OBJ + 0x21C, HOUSE)
    write32(HOUSE + 0x30, 3)
    write32(LOCO + 0xC, OBJ)
    write32(0x87F7E8 + 0x13C, ARRAY)
    write32(0x87F7E8 + 0x140, 0x40000)
    write32(0x87F914, 400)
    write32(0x87F918, 400)
    write32(0xA83D4C, HOUSE)
    uc.mem_write(0xA8E9A0, b'\0')
    # Synthetic getters: type, XYZ pointer, packed-cell pointer.
    for slot, offset, pointer, pop_bytes in [(0x84, 0, TYPE, 0), (0x48, 0x20, OBJ + 0x9C, 4), (0x1B8, 0x40, OBJ + 0x800, 4)]:
        write32(VT + slot, STUB + offset)
        uc.mem_write(STUB + offset, b'\xB8' + P(pointer) + (b'\xC3' if not pop_bytes else b'\xC2' + struct.pack('<H', pop_bytes)))
    write32(VT + 0x2F8, 0x41C160)
    uc.mem_write(VT + 0x2C, bytes(uc.mem_read(0x7EB058 + 0x2C, 4)))
    cells = {}
    for y in range(40, 61):
        for x in range(40, 61):
            address = CELLS + len(cells) * 0x200
            cells[x, y] = address
            write32(ARRAY + (y * 512 + x) * 4, address)
    rows = []
    def reset_counts():
        for address in cells.values():
            uc.mem_write(address + 0x7C, bytes(48))
    def counts(house=3):
        return {f'{x},{y}': word(address + 0x7C + house * 2) for (x, y), address in cells.items() if word(address + 0x7C + house * 2)}
    executed = []
    stop_at = [None]
    def hook(engine, address, size, _):
        executed.append(address)
        if address in stop_at[0]:
            engine.emu_stop()
    uc.hook_add(UC_HOOK_CODE, hook)
    def call(entry, this=OBJ, argument=0, end=None, argument2=0):
        executed.clear()
        stop_at[0] = () if end is None else (end if isinstance(end, tuple) else (end,))
        sp = STACK + 0x8000
        uc.mem_write(sp, P(STOP) + P(argument) + P(argument2) + bytes(28))
        uc.reg_write(UC_X86_REG_ESP, sp)
        uc.reg_write(UC_X86_REG_ECX, this)
        uc.emu_start(entry, STOP, timeout=1_000_000, count=100000)
        assert uc.reg_read(UC_X86_REG_EIP) in ((STOP,) if end is None else stop_at[0])
        return uc.reg_read(UC_X86_REG_EAX) & 0xFF
    def record(name, actual, expected, trace=None):
        passed = actual == expected
        rows.append({'name': name, 'actual': actual, 'expected': expected, 'passed': passed,
                     'executed_addresses': [hex(address) for address in (list(executed) if trace is None else trace)]})
        assert passed, rows[-1]
    center = int.from_bytes(CELL(50, 50), 'little')
    for radius in (0, 1, 2, 3):
        reset_counts()
        write32(TYPE + 0x5F0, radius)
        call(0x4DE7B0, argument=center)
        expected = {f'{50+x},{50+y}': 1 for x in range(-radius, radius) for y in range(-radius, radius) if x*x+y*y < radius*radius}
        record(f'add_strict_circle_r{radius}', counts(), expected)
        call(0x4DE940, argument=center)
        record(f'remove_balances_r{radius}', counts(), {})
    write32(TYPE + 0x5F0, 2)
    call(0x4DE7B0, argument=center)
    call(0x4DE7B0, argument=center)
    call(0x4DE940, argument=center)
    record('two_emitters_one_removed_keeps_one', word(cells[50, 50] + 0x7C + 6), 1)
    for altitude in (0, 1500):
        uc.mem_write(OBJ + 0x9C, struct.pack('<iii', 50*256, 50*256, altitude))
        record(f'visibility_xyz_z{altitude}', call(0x70D460, argument=HOUSE), 1)
    write32(HOUSE + 0x30, 4)
    record('other_house_no_coverage', call(0x70D460, argument=HOUSE), 0)
    write32(HOUSE + 0x30, 3)
    call(0x4DE940, argument=center)
    record('last_emitter_removed_visibility_false', call(0x70D460, argument=HOUSE), 0)
    call(0x4DE940, argument=center)
    record('guarded_remove_empty_no_underflow', counts(), {})
    # Destructor passes the empty-cell sentinel: removal resolves CURRENT XYZ,
    # not the stored sensor cell. Exercise mismatched centers explicitly.
    reset_counts()
    write32(TYPE + 0x5F0, 1)
    uc.mem_write(OBJ + 0x9C, struct.pack('<iii', 50*256, 50*256, 1500))
    call(0x4DE7B0, argument=center)
    uc.mem_write(OBJ + 0x55C, CELL(50, 50))
    uc.mem_write(OBJ + 0x9C, struct.pack('<iii', 55*256, 50*256, 1500))
    sentinel = read32(0x8B3D88)
    call(0x4DE940, argument=sentinel)
    record('sentinel_remove_uses_current_xyz_old_center_remains', counts(), {'50,50': 1})
    # A second emitter at B is represented by a real add call. Removing the
    # moved A at B consumes B's shared count; counts carry no emitter identity.
    second_center = int.from_bytes(CELL(55, 50), 'little')
    call(0x4DE7B0, argument=second_center)
    call(0x4DE940, argument=sentinel)
    record('sentinel_remove_can_consume_other_center_contribution', counts(), {'50,50': 1})
    call(0x4DE940, argument=center)
    record('explicit_original_center_balances_stale_contribution', counts(), {})
    # Positive control: original Foot update(parameter=2) prefix explicitly
    # removes at +55C and adds at current XYZ. Stop before unrelated map work.
    write32(VT + 0x4EC, 0x4DE940)
    write32(VT + 0x4E8, 0x4DE7B0)
    call(0x4DE7B0, argument=center)
    uc.mem_write(OBJ + 0x55C, CELL(50, 50))
    call(0x4D85D0, argument=2, end=0x4D8627)
    record('foot_update_2_prefix_migrates_sensor_center', counts(), {'55,50': 1})
    call(0x4DE940, argument=sentinel)
    record('migrated_center_sentinel_cleanup_balances', counts(), {})
    write32(TYPE + 0x5F0, 2)
    uc.mem_write(OBJ + 0x9C, struct.pack('<iii', 50*256, 50*256, 1500))
    # Real jumpjet state-3 prefix through real air-tracker call in one coarse bucket.
    # It updates +0x560 without updating the sensor grid in this bounded prefix.
    call(0x4DE7B0, argument=center)
    old_counts = counts()
    uc.mem_write(OBJ + 0x560, CELL(50, 50))
    uc.mem_write(OBJ + 0x800, CELL(51, 50))
    call(0x54BFF0, this=LOCO, end=0x54C060)
    record('state3_prefix_updates_airtracker_cell', read32(OBJ + 0x560), int.from_bytes(CELL(51, 50), 'little'))
    record('state3_prefix_sensor_grid_unchanged', counts(), old_counts)
    # Standalone raw count predicate signedness, not a practical population claim.
    for count, expected in [(0, 0), (1, 1), (32767, 1), (32768, 0), (65535, 0)]:
        uc.mem_write(cells[50, 50] + 0x7C + 6, struct.pack('<H', count))
        record(f'cell_count_signed_test_{count}', call(0x4870D0, this=cells[50, 50], argument=3), expected)
    write32(OBJ + 0x220, 2)
    write32(OBJ + 0x674, 0)
    uc.mem_write(TYPE + 0xC9A, b'\0')
    uc.mem_write(0xA8ED6B, b'\0')
    for count, expected in [(0, 5), (1, 3)]:
        uc.mem_write(cells[50, 50] + 0x7C + 6, struct.pack('<H', count))
        for altitude in (0, 1500):
            write32(OBJ + 0xA4, altitude)
            record(f'foot_visual_cloaked_count{count}_z{altitude}',
                   call(0x4DA4E0, argument=1, argument2=HOUSE), expected)
    for count, expected_stop in [(0, 0x6FC278), (1, 0x6FC2A3)]:
        uc.mem_write(cells[50, 50] + 0x7C + 6, struct.pack('<H', count))
        uc.reg_write(UC_X86_REG_ESI, OBJ)
        uc.reg_write(UC_X86_REG_EDI, cells[50, 50])
        call(0x6FC263, end=(0x6FC278, 0x6FC2A3))
        record(f'canfire_visual5_sensor_gate_count{count}',
               hex(uc.reg_read(UC_X86_REG_EIP)), hex(expected_stop))
    result = {'schema': 'flight-sensors-emulation-v1', 'binary_sha256': digest, 'unicorn_version': unicorn.__version__,
              'test_count': len(rows), 'all_passed': all(row['passed'] for row in rows),
              'stubs': ['synthetic vtable +0x84 returns TYPE', 'synthetic +0x48 returns OBJ+0x9C',
                        'synthetic +0x1B8 returns OBJ+0x800', 'synthetic empty map cells and owner index; no target/render callbacks'],
              'limits': ['Not a full game or naturally reached runtime state.', 'State-3 emulation stops at 0x54C060 before later movement logic.',
                         'The actual 0x4138C0 air-tracker call stays in one synthetic coarse bucket; vector resize branches are unexecuted.',
                         'No executable file is modified; no DLL is injected.'], 'results': rows}
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({'output': str(args.output), 'tests': len(rows), 'all_passed': result['all_passed']}))


if __name__ == '__main__':
    main()
