"""Regression checks for all four victim update sites on NPSE #359."""
import struct

import pytest
from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE
from unicorn.x86_const import (
    UC_X86_REG_ECX, UC_X86_REG_ESI, UC_X86_REG_ESP, UC_X86_REG_EIP,
)

from NP2_compiler.compiler import export_game, release_image
from NP2_compiler.patch import temporal_legionnaire_ie as old
from NP2_compiler.patch import temporal_target_guard as guard
from NP2_compiler.patch.fix_rng import _va_offset


@pytest.mark.parametrize('site', guard.SITES)
@pytest.mark.parametrize('case', [
    'null', 'live', 'helper', 'removed', 'empty', 'wrong_class',
    'retargeted', 'no_storage', 'over_capacity',
])
def test_update(site, case):
    u = Uc(UC_ARCH_X86, UC_MODE_32)
    u.mem_map(0x400000, 0x800000)
    base, victim, effect, house = 0x910000, 0x920000, 0x930000, 0x940000
    stack, storage, table = 0x960000, 0x970000, 0x980000
    update, kind, redraw, power = 0x71A760, 0x990000, 0x990020, 0x452210
    code, entries = guard.build(base)
    u.mem_write(base, code)

    def put(addr, value):
        u.mem_write(addr, struct.pack('<I', value))

    def get(addr):
        return struct.unpack('<I', u.mem_read(addr, 4))[0]

    put(victim, table)
    put(victim + 0x21C, house)
    put(victim + 0x270, 0x11223301)
    put(table + 0x2C, kind)
    put(table + 0x124, redraw)
    u.mem_write(kind, b'\xb8' + struct.pack('<I', 6 if site == 'building' else 15) + b'\xc3')
    u.mem_write(redraw, b'\xc2\x04\x00')
    u.mem_write(power, b'\xc3')
    u.mem_write(update, b'\xc3')
    put(0x7F51DC, update)
    put(0xB0EC64, 0 if case == 'no_storage' else storage)
    put(0xB0EC68, 2)
    put(0xB0EC70, {'empty': 0, 'over_capacity': 3}.get(case, 2))
    # A non-member must never be dereferenced, even to read its vtable.
    ref = {'null': 0, 'removed': 0xDEAD0000}.get(case, effect)
    put(victim + 0x278, ref)
    put(storage, effect)
    put(storage + 4, effect + 0x100)
    put(effect, 0 if case == 'wrong_class' else 0x7F5180)
    put(effect + 0x28, victim + 4 if case == 'retargeted' else victim)
    if case == 'helper':
        put(effect + 0x44, effect + 0x100)
    before = u.mem_read(effect, 0x200)
    calls = []

    def observe(cpu, pc, size, context):
        if pc in (kind, redraw, power, update):
            calls.append(pc)
            assert cpu.reg_read(UC_X86_REG_ECX) == (effect if pc == update else victim)
            if pc == redraw:
                assert get(cpu.reg_read(UC_X86_REG_ESP) + 4) == 2

    u.hook_add(UC_HOOK_CODE, observe)
    u.reg_write(UC_X86_REG_ESI, victim)
    u.reg_write(UC_X86_REG_ESP, stack)
    address, original = guard.SITES[site]
    end = address + len(original)
    u.emu_start(entries[site], end, count=150)
    assert u.reg_read(UC_X86_REG_EIP) == end
    assert u.reg_read(UC_X86_REG_ESP) == stack
    assert u.reg_read(UC_X86_REG_ESI) == victim
    assert u.mem_read(effect, 0x200) == before
    if case in ('live', 'helper', 'null'):
        assert calls == ([] if case == 'null' else [update])
        assert get(victim + 0x278) == ref
        assert get(victim + 0x270) == 0x11223301
    else:
        assert calls == ([kind, power, redraw] if site == 'building' else [kind, redraw])
        assert get(victim + 0x278) == 0
        assert get(victim + 0x270) == 0x11223300
        for off in (0x5778, 0x1FC):
            assert get(house + off) == int(site == 'building')


def test_lifecycle_and_conflict(tmp_path):
    path = tmp_path / 'gamemd.exe'
    export_game(release_image(), path, '5903', [old.NAME, guard.NAME])
    assert old.is_applied(path) and guard.is_applied(path)
    enabled = path.read_bytes()
    assert guard.apply(path)['patches_applied'] == 0
    assert guard.remove(path)['success']
    assert old.is_applied(path) and not guard.is_applied(path)
    assert guard.apply(path)['success']
    assert path.read_bytes() == enabled
    damaged = bytearray(enabled)
    damaged[_va_offset(enabled, guard.SITES['building'][0])] ^= 1
    path.write_bytes(damaged)
    assert not guard.is_applied(path)
    assert not guard.apply(path)['success']
    assert not guard.remove(path)['success']
    assert path.read_bytes() == damaged
