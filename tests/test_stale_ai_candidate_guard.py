import importlib
import shutil
import struct

import pefile
import pytest
from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE
from unicorn.x86_const import *

from patch_audit_baseline import baseline

SOURCE = baseline()
PATCH = importlib.import_module('launcher_lib.core.patch.stale_ai_candidate_guard')
STOPS = {0xC29BD8: 0x6F3705, 0xC29BF8: 0x6F3738,
         0xC29C18: 0x6F7D44, 0xC29C38: 0x6FCB71}
BASE_REG = {0xC29BD8: UC_X86_REG_EAX, 0xC29BF8: UC_X86_REG_EDX,
            0xC29C18: UC_X86_REG_ECX, 0xC29C38: UC_X86_REG_EDI}
INDEX_REG = {0xC29BD8: UC_X86_REG_ECX, 0xC29BF8: UC_X86_REG_EAX,
             0xC29C18: UC_X86_REG_EAX, 0xC29C38: UC_X86_REG_EAX}


def run_lookup(raw, site, base, index, ext_pointer=0x30002000):
    pe = pefile.PE(data=raw)
    image = pe.get_memory_mapped_image()
    u = Uc(UC_ARCH_X86, UC_MODE_32)
    image_size = (pe.OPTIONAL_HEADER.SizeOfImage + 0xFFF) & ~0xFFF
    u.mem_map(0x400000, image_size)
    u.mem_write(0x400000, image)
    u.mem_map(0x30000000, 0x10000)
    u.mem_map(0x31000000, 0x1000)
    obj = 0x30001000
    if base == 'valid':
        base_value = obj
        u.mem_write(obj + 0x1FC, struct.pack('<I', ext_pointer))
        u.mem_write(obj + 0xA0, struct.pack('<d', 12.5))
        if ext_pointer:
            u.mem_write(ext_pointer + max(0, index - 11) * 8, struct.pack('<d', 23.5))
    else:
        base_value = base
    u.reg_write(BASE_REG[site], base_value)
    u.reg_write(INDEX_REG[site], index)

    def stop_at_tail(uc, address, size, _):
        if address == STOPS[site]:
            uc.emu_stop()

    u.hook_add(UC_HOOK_CODE, stop_at_tail)
    u.emu_start(site, 0, count=1000)
    result_address = 0x31000000
    store_st0 = b'\xdd\x1d' + struct.pack('<I', result_address)
    u.mem_write(0x31000100, store_st0)
    u.emu_start(0x31000100, 0, count=1)
    return struct.unpack('<d', u.mem_read(result_address, 8))[0]


@pytest.mark.parametrize('site', list(STOPS))
@pytest.mark.parametrize('index', [0, 11, 0x4105F5, 0xE9999999, 0xE0000000])
def test_invalid_extension_source_returns_zero_without_dereference(tmp_path, site, index):
    path = tmp_path / 'game.exe'
    shutil.copyfile(SOURCE, path)
    assert PATCH.apply(path)['success']
    assert run_lookup(path.read_bytes(), site, 2, index) == 0


@pytest.mark.parametrize('site', list(STOPS))
def test_valid_inline_and_extension_values_preserve_native_lookup(tmp_path, site):
    path = tmp_path / 'game.exe'
    shutil.copyfile(SOURCE, path)
    assert PATCH.apply(path)['success']
    assert run_lookup(path.read_bytes(), site, 'valid', 0) == pytest.approx(12.5)
    assert run_lookup(path.read_bytes(), site, 'valid', 11) == pytest.approx(23.5)


def test_missing_extension_array_returns_zero(tmp_path):
    path = tmp_path / 'game.exe'
    shutil.copyfile(SOURCE, path)
    assert PATCH.apply(path)['success']
    assert run_lookup(path.read_bytes(), 0xC29BF8, 'valid', 11, ext_pointer=0) == 0


def test_install_remove_reinstall_and_patch_list_registration(tmp_path):
    from launcher_lib.core.patch.patch_exe import DEFAULT_PATCH_LIST, PATCHES, PatchExe

    assert PATCH.NAME in DEFAULT_PATCH_LIST
    assert PATCHES[PATCH.NAME] is PATCH
    assert PatchExe('unused.exe', {'patch_list': ['ai_sell_ie_guard']}).patch_names() == [PATCH.NAME]
    path = tmp_path / 'game.exe'
    shutil.copyfile(SOURCE, path)

    class Config(dict):
        def set(self, key, value):
            self[key] = value

        def save_if_dirty(self):
            pass

    config = Config(patch_list=list(DEFAULT_PATCH_LIST))
    manager = PatchExe(str(path), config)
    assert manager.ensure(), manager.last_error
    assert PATCH.is_applied(path)
    config['patch_list'].remove(PATCH.NAME)
    assert manager.ensure(), manager.last_error
    assert not PATCH.is_applied(path)
    config['patch_list'].append(PATCH.NAME)
    assert manager.ensure(), manager.last_error
    assert PATCH.is_applied(path)


def test_renamed_patch_recognizes_and_removes_previous_payload(tmp_path):
    path = tmp_path / 'game.exe'
    shutil.copyfile(SOURCE, path)
    assert PATCH.apply(path)['success']
    data = bytearray(path.read_bytes())
    data = data.replace(b'WAW_STALE_AI_CANDIDATE_GUARD_V3\0', PATCH.CURRENT_MARKER)
    path.write_bytes(data)
    assert PATCH._is_legacy_applied(data)
    assert PATCH.is_applied(path)
    assert PATCH.remove(path)['success']
    assert not PATCH.is_applied(path)
