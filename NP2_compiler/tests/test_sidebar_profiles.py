from pathlib import Path

import pytest
from unicorn import Uc, UC_ARCH_X86, UC_MODE_32
from unicorn.x86_const import UC_X86_REG_EAX, UC_X86_REG_EDX, UC_X86_REG_ECX, UC_X86_REG_ESP, UC_X86_REG_EIP

from NP2_compiler.compiler import PATCHES, release_image, export_game
from NP2_compiler.patch import sidebar_rows
from NP2_compiler.profiles import inspect_image, SAMPLES


def test_all_sidebar_divisions():
    base = 0x1000000
    code, entries = sidebar_rows.build(base)
    u = Uc(UC_ARCH_X86, UC_MODE_32)
    u.mem_map(base, 0x10000)
    u.mem_map(0x6a0000, 0x10000)
    u.mem_write(base, code)
    assert len(entries) == 29
    for name, (site, original) in sidebar_rows.SITES.items():
        result = UC_X86_REG_EAX if original[-1] == 0xc1 else UC_X86_REG_EDX
        temp = UC_X86_REG_EAX if original[1] == 0xe8 else UC_X86_REG_ECX
        for rows in (0, 19, 29, 30, 31, 42, 80):
            u.reg_write(UC_X86_REG_ESP, base+0x8000)
            u.reg_write(result, rows)
            u.reg_write(temp, rows)
            u.emu_start(entries[name], site+5, count=12)
            assert u.reg_read(UC_X86_REG_EIP) == site+5
            assert u.reg_read(result) == min(rows, 30)
            assert u.reg_read(UC_X86_REG_ESP) == base+0x8000


def test_profiles_and_custom_import(tmp_path):
    assert inspect_image(release_image()) == SAMPLES[0]
    for version, digest, exact, legacy in SAMPLES:
        assert set(exact.split()).isdisjoint(legacy.split())
        assert set(exact.split()+legacy.split()) <= PATCHES.keys()
    before, after, latest = [set((cur+' '+old).split()) for _, _, cur, old in SAMPLES[3:6]]
    assert after == before | {'sidebar_rows'}
    assert latest == after | {'observer_flags'}
    assert latest == set(SAMPLES[-3][2].split())
    assert SAMPLES[-2][2] == SAMPLES[-1][2]
    assert latest | {'temporal_target_guard'} == set(SAMPLES[-1][2].split())
    path = tmp_path / 'gamemd-5092.exe'
    export_game(release_image(), path, '5093', ['sidebar_rows'])
    version, _, exact, _ = inspect_image(path)
    assert (version, exact) == ('5093', 'sidebar_rows')
    assert sidebar_rows.remove(path)['success']
    assert not sidebar_rows.is_applied(path)
    path.write_bytes(b'bad')
    with pytest.raises(ValueError):
        inspect_image(path)
