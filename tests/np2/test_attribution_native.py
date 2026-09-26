"""Execute attribution prototypes in an isolated Windows x86 process.

Run from repo root: conda run -n waw2 python -B tests/np2/test_attribution_native.py
Uses synthetic engine objects/functions; does not prove game compatibility.
"""
import base64
import json
from pathlib import Path
import struct
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from tests.np2.attribution_payload import (build_animation_creation_bridge,
                                         build_animation_damage_bridge,
                                         build_resolve_invoker, build_resolve_house)
from launcher_lib.core.patch.ini_auto_loading_payload import X86


def dword(*values):
    return struct.pack('<' + 'I' * len(values), *values)


# The CLR occupies some original engine VAs. Map the synthetic engine at a
# uniform offset and relocate only encoded engine addresses, not instructions.
BIAS = 0x30000000
ENTRY, RESOLVER, BRIDGE = (BIAS + n for n in (0xD02000, 0xD00000, 0xD01000))
SAVED_SP, RESULT, ARGS = (BIAS + n for n in (0xE00000, 0xE00100, 0xE00200))
ANIM, SOURCE, UNIT, TABLE, VTABLE = (BIAS + n for n in (0xE01000, 0xE02000, 0xE03000, 0xE04000, 0xE05000))
STACK = BIAS + 0xE0F000
HOUSE_RESOLVER = BIAS + 0xD05000
HOUSE, HOUSE_TABLE = BIAS + 0xE06000, BIAS + 0xE07000
REGS = {'eax': 41, 'ecx': 0x1234, 'edx': 0x5678, 'ebx': 0x3344,
        'ebp': 0x5566, 'esi': SOURCE, 'edi': 0x7788}


class Fixture:
    def __init__(self, name, registers=None):
        self.name = name
        self.blocks = []
        self.expected = {}
        self.registers = dict(REGS, **(registers or {}))
        self.x = X86(ENTRY)
        self.x.emit(b'\x9c\x60\x89\x25' + dword(SAVED_SP))
        self.x.emit(b'\xbc' + dword(STACK))
        for i, reg in enumerate(('eax', 'ecx', 'edx', 'ebx', 'esp', 'ebp', 'esi', 'edi')):
            if reg != 'esp':
                self.x.emit(bytes((0xB8 + i,)) + dword(self.registers[reg]))
        self.x.emit(b'\x68' + dword(0x203) + b'\x9d')

    def put(self, address, data):
        self.blocks.append({'address': address, 'data': base64.b64encode(data).decode()})

    def prototype(self, address, data):
        import capstone
        from capstone.x86 import X86_OP_IMM, X86_OP_MEM
        cs = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
        cs.detail = True
        relocated = bytearray(data)
        for ins in cs.disasm(data, address):
            for operand in ins.operands:
                if operand.type == X86_OP_MEM and not operand.mem.base and not operand.mem.index:
                    target = operand.mem.disp
                    if 0x400000 <= target < 0xC00000:
                        assert ins.disp_size == 4
                        struct.pack_into('<I', relocated, ins.address-address+ins.disp_offset, target+BIAS)
                elif operand.type == X86_OP_IMM and ins.mnemonic in ('call', 'jmp'):
                    target = operand.imm
                    if 0x400000 <= target < 0xC00000:
                        assert ins.imm_size == 4
                        struct.pack_into('<i', relocated, ins.address-address+ins.imm_offset,
                                         target+BIAS-ins.address-ins.size)
        self.put(address, bytes(relocated))

    def expect(self, address, value):
        self.expected[address] = value

    def capture(self, address):
        x = X86(address)
        x.emit(b'\x9c\x60\x89\xe6\xbf' + dword(RESULT))
        x.emit(b'\xb9' + dword(9) + b'\xfc\xf3\xa5')
        x.emit(b'\x8b\x25' + dword(SAVED_SP) + b'\x61\x9d\xc3')
        self.put(address, x.finish()[0])

    def expect_registers(self, **changes):
        values = dict(self.registers, **changes)
        values['esp'] = STACK - 4  # pushfd precedes pushad
        for i, reg in enumerate(('edi', 'esi', 'ebp', 'esp', 'ebx', 'edx', 'ecx', 'eax')):
            self.expect(RESULT + i * 4, values[reg])
        self.expect(RESULT + 32, 0x203)

    def finish(self):
        self.put(ENTRY, self.x.finish()[0])
        pages = sorted({block['address'] & ~0xFFFF for block in self.blocks} | {BIAS + 0xE00000})
        return {'pages': pages, 'blocks': self.blocks, 'entry': ENTRY,
                'reads': list(self.expected)}


def resolver_fixture(name, kind=1, node_id=41, object_id=41, count=1,
                     pointer=UNIT, table=TABLE, requested=41, alive=True, health=100):
    f = Fixture(name, {'eax': requested})
    f.prototype(RESOLVER, build_resolve_invoker(RESOLVER))
    f.put(BIAS + 0xB0E840, dword(table, count))
    f.put(TABLE, dword(node_id, pointer))
    f.put(UNIT, dword(VTABLE))
    f.put(UNIT + 0x10, dword(object_id))
    f.put(UNIT + 0x90, dword(int(alive)))
    f.put(UNIT + 0x6C, dword(health & 0xFFFFFFFF))
    f.put(VTABLE + 0x2C, dword(BIAS + 0xD03000))
    # Deliberately clobber volatile registers inside virtual WhatAmI.
    f.put(BIAS + 0xD03000, b'\xb8' + dword(kind) + b'\xb9' + dword(99)
          + b'\xba' + dword(100) + b'\xc3')
    f.x.call(RESOLVER)
    end = ENTRY + len(f.x.code)
    f.capture(end)
    valid = (requested > 0 and table and count > 0 and node_id == requested
             and pointer and object_id == requested and kind in (1, 2, 6, 15)
             and alive and health > 0)
    f.expect_registers(eax=UNIT if valid else 0)
    return f


def creation_fixture(trailer=False, success=True, attributed=True, house=True):
    f = Fixture('creation trailer=%s success=%s attributed=%s' % (trailer, success, attributed))
    f.prototype(BRIDGE, build_animation_creation_bridge(BRIDGE, trailer=trailer))
    f.put(ANIM + 0xD0, dword(0xFFFFFFFF))
    f.put(ANIM + 0x180, dword(0x3456))
    f.put(ANIM + 0x124, dword(0xFFFFFFFF))
    if trailer:
        f.put(SOURCE + 0xD0, dword(41 if attributed else 0xFFFFFFFF))
        f.put(SOURCE + 0x180, dword(0x6789))
        f.put(SOURCE + 0x124, dword(2 if house else 0xFFFFFFFF))
    else:
        f.put(SOURCE + 0xB0, dword(UNIT if attributed else 0))
        f.put(UNIT + 0x10, dword(41))
        f.put(UNIT + 0x21C, dword(HOUSE if house else 0))
        f.put(HOUSE + 0x30, dword(2))
    ctor = X86(BIAS + 0x421EA0)
    ctor.emit(b'\xff\x05' + dword(ARGS + 32))
    ctor.emit(b'\x89\x0d' + dword(ARGS))
    for i in range(7):
        ctor.emit(b'\x8b\x44\x24' + bytes((4 + i * 4,)))
        ctor.emit(b'\xa3' + dword(ARGS + 4 + i * 4))
        f.expect(ARGS + 4 + i * 4, 100 + i)
    ctor.emit(b'\xb8' + dword(ANIM if success else 0))
    ctor.emit(b'\xb9' + dword(99) + b'\xba' + dword(100))
    ctor.emit(b'\x68' + dword(0x203) + b'\x9d\xc2\x1c\x00')
    f.put(BIAS + 0x421EA0, ctor.finish()[0])
    f.expect(ARGS, REGS['ecx'])
    f.expect(ARGS + 32, 1)
    for i in reversed(range(7)):
        f.x.emit(b'\x68' + dword(100 + i))
    f.x.jump(BRIDGE)
    f.capture(BIAS + (0x424322 if trailer else 0x469C98))
    f.expect_registers(eax=ANIM if success else 0, ecx=99, edx=100)
    f.expect(ANIM + 0xD0, 41 if success and attributed else -1)
    f.expect(ANIM + 0x180, 0x3456)
    f.expect(ANIM + 0x124, 2 if success and attributed and house else -1)
    return f


def damage_fixture(invoker_id, live, active=True, house_index=2, defeated=False):
    f = Fixture('damage id=%d indexed=%s active=%s' % (invoker_id, live, active), {'esi': ANIM})
    f.prototype(BRIDGE, build_animation_damage_bridge(BRIDGE, RESOLVER, HOUSE_RESOLVER))
    f.prototype(RESOLVER, build_resolve_invoker(RESOLVER))
    f.prototype(HOUSE_RESOLVER, build_resolve_house(HOUSE_RESOLVER))
    f.put(BIAS+0xA8022C, dword(HOUSE_TABLE))
    f.put(BIAS+0xA80238, dword(3))
    f.put(HOUSE_TABLE, dword(0, 0, HOUSE))
    f.put(HOUSE+0x30, dword(2))
    f.put(HOUSE+0x1F5, bytes((int(defeated),)))
    f.put(BIAS + 0xB0E840, dword(TABLE, int(live)))
    f.put(TABLE, dword(41, UNIT))
    f.put(UNIT, dword(VTABLE))
    f.put(UNIT + 0x10, dword(41))
    f.put(UNIT + 0x90, dword(int(active)))
    f.put(UNIT + 0x6C, dword(100))
    f.put(VTABLE + 0x2C, dword(BIAS + 0xD03000))
    f.put(BIAS + 0xD03000, b'\xb8' + dword(15) + b'\xc3')
    f.put(ANIM + 0xD0, dword(invoker_id & 0xFFFFFFFF))
    f.put(ANIM + 0x180, dword(0x6789))
    f.put(ANIM + 0x124, dword(house_index & 0xFFFFFFFF))
    # DamageArea mock records original registers/flags and its four arguments.
    x = X86(BIAS + 0x489280)
    x.emit(b'\x9c\x60')
    for i in range(4):
        x.emit(b'\x8b\x44\x24' + bytes((40 + i * 4,)))
        x.emit(b'\xa3' + dword(ARGS + i * 4))
    x.emit(b'\x61\x9d\xc2\x10\x00')
    f.put(BIAS + 0x489280, x.finish()[0])
    for arg in (0, 1, 0x9876, 0):
        f.x.emit(b'\x68' + dword(arg))
    f.x.call(BRIDGE)
    f.capture(ENTRY + len(f.x.code))
    f.expect_registers()
    for i, value in enumerate((UNIT if live and active and invoker_id == 41 else 0,
                               0x9876, 1, HOUSE if invoker_id > 0 and house_index == 2 else 0)):
        f.expect(ARGS + i * 4, value)
    return f


def house_fixture(name, index=2, count=3, pointer=HOUSE, slot_id=2, table=HOUSE_TABLE):
    f = Fixture('house resolver '+name, {'eax': index & 0xFFFFFFFF})
    f.prototype(HOUSE_RESOLVER, build_resolve_house(HOUSE_RESOLVER))
    f.put(BIAS+0xA8022C, dword(table))
    f.put(BIAS+0xA80238, dword(count))
    f.put(HOUSE_TABLE, dword(0, 0, pointer))
    f.put(HOUSE+0x30, dword(slot_id))
    f.x.call(HOUSE_RESOLVER)
    f.capture(ENTRY+len(f.x.code))
    valid = index == 2 and count > 2 and pointer and slot_id == 2 and table
    f.expect_registers(eax=HOUSE if valid else 0)
    return f


def main():
    fixtures = [resolver_fixture('type %d' % kind, kind=kind) for kind in (1, 2, 6, 15, 3)]
    for name, args in (
        ('empty', {'count': 0}), ('null table', {'table': 0}),
        ('missing', {'node_id': 40}), ('reused pointer', {'object_id': 42}),
        ('null object', {'pointer': 0}), ('zero ID', {'requested': 0}),
        ('dead but indexed', {'alive': False}),
        ('zero health but indexed', {'health': 0}),
        ('negative health but indexed', {'health': -1}),
    ):
        fixtures.append(resolver_fixture(name, **args))
    for match in (False, True):
        fixture = resolver_fixture('scan three nodes match=%s' % match, count=3)
        fixture.put(TABLE, dword(12, 0, 13, 0, 41 if match else 14, UNIT))
        fixture.expected[RESULT + 28] = UNIT if match else 0
        fixtures.append(fixture)
    fixtures += [creation_fixture(trailer, success, attributed)
                 for trailer in (False, True) for success in (False, True)
                 for attributed in (False, True)]
    fixtures += [damage_fixture(i, live) for i in (-1, 41) for live in (False, True)]
    fixtures.append(damage_fixture(41, True, active=False))
    fixtures += [creation_fixture(trailer=trailer, house=False) for trailer in (False, True)]
    fixtures += [damage_fixture(41, False, defeated=True),
                 damage_fixture(41, True, house_index=-1)]
    for name, kwargs in (
        ('valid', {}), ('negative', {'index': -1}), ('past end', {'index': 3}),
        ('empty', {'count': 0}), ('null table', {'table': 0}),
        ('null slot', {'pointer': 0}), ('wrong slot ID', {'slot_id': 1}),
    ):
        fixtures.append(house_fixture(name, **kwargs))
    run_fixtures(fixtures)


def run_fixtures(fixtures):
    payload = json.dumps([f.finish() for f in fixtures])
    runner = Path(__file__).with_name('run_x86_fixture.ps1')
    process = subprocess.run([
        r'C:\Windows\SysWOW64\WindowsPowerShell\v1.0\powershell.exe',
        '-NoProfile', '-NonInteractive', '-ExecutionPolicy', 'Bypass', '-File', str(runner)
    ], input=payload, text=True, capture_output=True, timeout=60)
    if process.returncode:
        raise RuntimeError(process.stdout + process.stderr)
    results = json.loads(process.stdout)
    assert len(results) == len(fixtures)
    for fixture, values in zip(fixtures, results):
        for (address, expected), actual in zip(fixture.expected.items(), values):
            assert actual == expected, (fixture.name, hex(address), actual, expected)
        assert len(values) == len(fixture.expected)
        print('PASS', fixture.name)
    print('%d native x86 fixture cases passed' % len(fixtures))


if __name__ == '__main__':
    main()
