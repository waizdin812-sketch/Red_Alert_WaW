"""Execute the native anger ranking with real patched x86 branches."""
import importlib
import shutil
import struct
from pathlib import Path

import pefile
import pytest
from unicorn import Uc, UC_ARCH_X86, UC_MODE_32
from unicorn.x86_const import *

from patch_audit_baseline import baseline
SOURCE = baseline()


def rank(raw, entry, passive=True, human=False, defeated=False, allied=False, all_neutral=False, reverse=False):
    pe = pefile.PE(data=raw)
    u = Uc(UC_ARCH_X86, UC_MODE_32)
    u.mem_map(0x400000, (pe.OPTIONAL_HEADER.SizeOfImage + 4095) & ~4095)
    u.mem_write(0x400000, pe.get_memory_mapped_image())
    u.mem_map(0x20000000, 0x40000)
    owner, neutral, player = 0x20000000, 0x20008000, 0x20010000
    nodes, nt, pt, stack, end = 0x20018000, 0x20019000, 0x2001A000, 0x20030000, 0x2003F000
    def put(a, v):
        u.mem_write(a, struct.pack('<I', v & 0xFFFFFFFF))
    for house, typ, idx in ((owner,pt,0),(neutral,nt,1),(player,pt,2)):
        put(house + 0x30, idx)
        put(house + 0x34, typ)
    u.mem_write(nt + 0x1A6, bytes([passive]))
    u.mem_write(owner + 0x1EC, bytes([human]))
    u.mem_write(neutral + 0x1F5, bytes([defeated]))
    put(owner + 0x5788, 2 if allied else 0)
    put(owner + 0x5608, nodes)
    put(owner + 0x5614, 2)
    put(nodes, neutral)
    put(nodes + 4, 1000)
    put(nodes + 8, player)
    put(nodes + 12, 10)
    if all_neutral:
        put(player + 0x34, nt)
    if reverse:
        u.mem_write(nodes, bytes(u.mem_read(nodes+8,8)) + bytes(u.mem_read(nodes,8)))
    put(owner + 0x16134, 2)
    put(0xA8022C, 0x2001B000)
    put(0xA80238, 3)
    for idx, house in enumerate((owner, neutral, player)):
        put(0x2001B000 + idx*4, house)
    # The NPSE prepass picks a fallback house; ranking is the unit under test.
    u.mem_write(0xBA0A00, bytes.fromhex('8bc1c3'))
    put(stack, end)
    put(stack + 4, 0)
    put(stack + 8, 0)
    u.reg_write(UC_X86_REG_ESP, stack)
    u.reg_write(UC_X86_REG_ECX, owner)
    u.emu_start(entry, end, count=20000)
    assert u.reg_read(UC_X86_REG_EIP) == end
    assert u.reg_read(UC_X86_REG_ESP) == stack + 12
    return struct.unpack('<i', u.mem_read(owner + 0x5600, 4))[0]


@pytest.mark.parametrize('entry', [0x504790, 0xBA0B40])
def test_baseline_neutral_anger_steals_primary_enemy(entry):
    assert rank(SOURCE.read_bytes(), entry) == 1


@pytest.mark.parametrize('entry', [0x504790, 0xBA0B40])
def test_patch_selects_player_over_neutral_anger(tmp_path, entry):
    patch = importlib.import_module('launcher_lib.core.patch.ai_ignore_neutral')
    path = tmp_path / 'game.exe'
    shutil.copyfile(SOURCE, path)
    result = patch.apply(path)
    assert result['success'], result
    raw = path.read_bytes()
    assert rank(raw, entry) == 2
    assert rank(raw, entry, passive=False) == 1
    assert rank(raw, entry, human=True) == 1
    assert rank(raw, entry, defeated=True) == 2
    assert rank(raw, entry, allied=True) == 2
    assert rank(raw, entry, reverse=True) == 2
    assert rank(raw, entry, all_neutral=True) == -1


@pytest.mark.parametrize('passive,human,has_owner,reject', [(True,False,True,True),(False,False,True,False),(True,True,True,False),(False,False,False,True)])
def test_autotarget_filter_preserves_normal_and_human_paths(tmp_path,passive,human,has_owner,reject):
    patch = importlib.import_module('launcher_lib.core.patch.ai_ignore_neutral')
    path = tmp_path / 'game.exe'
    shutil.copyfile(SOURCE, path)
    assert patch.apply(path)['success']
    pe = pefile.PE(str(path))
    u = Uc(UC_ARCH_X86, UC_MODE_32)
    u.mem_map(0x400000, (pe.OPTIONAL_HEADER.SizeOfImage + 4095) & ~4095)
    u.mem_write(0x400000, pe.get_memory_mapped_image())
    u.mem_map(0x20000000, 0x20000)
    actor, candidate, owner, neutral, typ, stack, end = [0x20000000 + x for x in (0,0x1000,0x2000,0x4000,0x6000,0x10000,0x18000)]
    def put(a,v): u.mem_write(a,struct.pack('<I',v))
    put(actor + 0x21C,owner)
    put(candidate + 0x21C,neutral if has_owner else 0)
    put(neutral + 0x34,typ)
    u.mem_write(typ + 0x1A6,bytes([passive]))
    u.mem_write(owner + 0x1EC,bytes([human]))
    put(stack,end)
    put(stack+16,candidate)
    u.reg_write(UC_X86_REG_ESP,stack)
    u.reg_write(UC_X86_REG_ECX,actor)
    stop = end if reject else 0x6F7CA5
    u.emu_start(0x6F7CA0,stop,count=1000)
    assert u.reg_read(UC_X86_REG_EIP)==stop
    if reject:
        assert u.reg_read(UC_X86_REG_EAX)==0
        assert u.reg_read(UC_X86_REG_ESP)==stack+32
    else:
        assert u.reg_read(UC_X86_REG_ESP)==stack-52
    assert u.reg_read(UC_X86_REG_ECX)==actor


def test_install_remove_reenable_and_reject_changed_hook(tmp_path):
    from launcher_lib.core.patch import ai_ignore_neutral as patch
    path=tmp_path/'game.exe'
    shutil.copyfile(SOURCE,path)
    assert patch.apply(path)['success']
    applied=path.read_bytes()
    assert patch.is_applied(path)
    assert patch.apply(path)['patches_applied']==0
    assert path.read_bytes()==applied
    assert patch.remove(path)['success']
    assert not patch.is_applied(path)
    assert patch.apply(path)['success']
    assert path.read_bytes()==applied
    raw=bytearray(SOURCE.read_bytes())
    pe=pefile.PE(data=raw)
    raw[pe.get_offset_from_rva(0x5047E2-0x400000)]^=1
    path.write_bytes(raw)
    assert not patch.apply(path)['success']
    assert path.read_bytes()==raw


@pytest.mark.parametrize('damage', ['payload','context','version'])
def test_reject_corrupt_or_incompatible_image_without_writing(tmp_path,damage):
    from launcher_lib.core.patch import ai_ignore_neutral as patch
    path=tmp_path/'game.exe'
    shutil.copyfile(SOURCE,path)
    if damage=='payload':
        assert patch.apply(path)['success']
    raw=bytearray(path.read_bytes())
    pe=pefile.PE(data=raw)
    if damage=='payload':
        section=next(s for s in pe.sections if s.Name.rstrip(bytes([0]))==b'.aineutr')
        offset=section.PointerToRawData
    elif damage=='context':
        offset=pe.get_offset_from_rva(0x5047EB-0x400000)
    else:
        offset=pe.DOS_HEADER.e_lfanew+8
    raw[offset]^=1
    path.write_bytes(raw)
    assert not patch.is_applied(path)
    assert not patch.apply(path)['success']
    assert path.read_bytes()==raw


def test_launcher_default_combination_and_opt_out(tmp_path):
    from launcher_lib.core.patch import ai_ignore_neutral as patch
    from launcher_lib.core.patch.patch_exe import PatchExe, DEFAULT_PATCH_LIST
    class Config(dict):
        def set(self,k,v): self[k]=v
        def save_if_dirty(self): pass
    assert patch.NAME in DEFAULT_PATCH_LIST
    path=tmp_path/'game.exe'
    shutil.copyfile(SOURCE,path)
    cfg=Config(patch_list=list(DEFAULT_PATCH_LIST))
    manager=PatchExe(str(path),cfg)
    assert manager.ensure(),manager.last_error
    assert manager.ensure(),manager.last_error
    assert patch.is_applied(path)
    cfg['patch_list'].remove('ai_ignore_neutral')
    assert manager.ensure(),manager.last_error
    assert not patch.is_applied(path)
