"""Execute the real impact constructor call and native MakeInfantry owner choice."""
import importlib
import shutil
import struct
from pathlib import Path

import pefile
import pytest
from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE
from unicorn.x86_const import *

from patch_audit_baseline import baseline
from animation_rules_fixture import install_unit_rules
SOURCE = baseline()
HOUSE = 0x20003000
CIVILIAN = 0x20005000


def spawn_owner(raw, source=True, make_index=18, existing=0, defeated=False, fields=None):
    pe = pefile.PE(data=raw)
    u = Uc(UC_ARCH_X86, UC_MODE_32)
    u.mem_map(0x400000, (pe.OPTIONAL_HEADER.SizeOfImage+4095)&~4095)
    u.mem_write(0x400000, pe.get_memory_mapped_image())
    u.mem_map(0x20000000, 0x40000)
    bullet, unit, anim, typ = 0x20001000, 0x20002000, 0x20007000, 0x20008000
    stack = 0x2003E000
    def put(a, v): u.mem_write(a, struct.pack('<I', v & 0xFFFFFFFF))
    def get(a): return struct.unpack('<I', u.mem_read(a, 4))[0]
    put(bullet+0xB0, unit if source else 0)
    put(unit+0x21C, HOUSE)
    install_unit_rules(u, unit, fields or {})
    u.mem_write(typ+0x24, b'SPAWN\0')
    put(anim+0xC8, typ); put(anim+0x180, existing)
    put(typ+0x34C, make_index)
    u.mem_write(HOUSE+0x1F5, bytes([defeated]))
    put(CIVILIAN+0x34, 0x20006000); put(0x20006000+0xBC, 77)
    put(0xA80238, 1); put(0xA8022C, 0x20009000); put(0x20009000, CIVILIAN)
    put(0x8871E0, 0x2000A000); put(0x2000A000+0xCE8, 0x2000B000)
    put(0x2000B000+18*4, 0x2000C000); put(0x2000C000+0xDF8, 0)
    put(0xA8E34C, 0x2000D000); put(0x2000D000, 0x2000E000)
    put(0x2000E000, 0x2000F000); put(0x2000F000+0x8C, 0x20010000)
    created = []
    def hook(uc, address, size, _):
        sp = uc.reg_read(UC_X86_REG_ESP)
        if address == 0x421EA0:
            # Only allocation/constructor scaffolding is stubbed. The actual
            # impact call, patch, fallback, and CreateObject argument are run.
            uc.reg_write(UC_X86_REG_EAX, anim)
            uc.reg_write(UC_X86_REG_EIP, get(sp))
            uc.reg_write(UC_X86_REG_ESP, sp+32)
        elif address == 0x6A46D0:
            uc.reg_write(UC_X86_REG_EAX, 77)
            uc.reg_write(UC_X86_REG_EIP, get(sp))
            uc.reg_write(UC_X86_REG_ESP, sp+4)
        elif address == 0x20010000:
            created.append(get(sp+4))
            uc.reg_write(UC_X86_REG_EAX, 0x20011000)
            uc.reg_write(UC_X86_REG_EIP, get(sp))
            uc.reg_write(UC_X86_REG_ESP, sp+8)
    u.hook_add(UC_HOOK_CODE, hook)
    u.reg_write(UC_X86_REG_ESI, bullet); u.reg_write(UC_X86_REG_EDI, anim)
    u.reg_write(UC_X86_REG_ECX, anim); u.reg_write(UC_X86_REG_ESP, stack-28)
    u.emu_start(0x469C93, 0x469C98, count=1000)
    assert u.reg_read(UC_X86_REG_EIP) == 0x469C98
    assert u.reg_read(UC_X86_REG_EAX) == anim
    assert u.reg_read(UC_X86_REG_ESI) == bullet
    assert u.reg_read(UC_X86_REG_ESP) == stack
    assigned = get(anim+0x180)
    if make_index == 18:
        u.reg_write(UC_X86_REG_ESI, anim)
        u.emu_start(0x424988, 0x424A1F, count=1000)
        assert u.reg_read(UC_X86_REG_EIP) == 0x424A1F
    return assigned, created


def test_native_impact_lacks_owner_and_spawn_falls_back_to_civilian():
    assert spawn_owner(SOURCE.read_bytes()) == (0, [CIVILIAN])


@pytest.mark.parametrize('fields,expected', [
    ({}, CIVILIAN),
    ({('SPAWN','InfantryFromWarhead'): False}, CIVILIAN),
    ({('OTHER','AnimationInfantryOwner'): True}, CIVILIAN),
    ({('FIRER','AnimationDamageRecord'): True}, CIVILIAN),
    ({('SPAWN','InfantryFromWarhead'): True}, HOUSE),
])
def test_weapon_spawn_inherits_firing_house(tmp_path, fields, expected):
    patch = importlib.import_module('launcher_lib.core.patch.animation_infantry_owner')
    p = tmp_path/'game.exe'; shutil.copyfile(SOURCE, p)
    assert patch.apply(p)['success']
    assert spawn_owner(p.read_bytes(), fields=fields) == (HOUSE if expected == HOUSE else 0, [expected])


@pytest.mark.parametrize('source,make_index,existing,expected', [
    (False, 18, 0, (0, [CIVILIAN])),
    (True, -1, 0, (0, [])),
    (True, 18, CIVILIAN, (CIVILIAN, [CIVILIAN])),
])
def test_missing_source_non_spawner_and_explicit_owner(tmp_path, source, make_index, existing, expected):
    from launcher_lib.core.patch import animation_infantry_owner as patch
    p=tmp_path/'game.exe';shutil.copyfile(SOURCE,p)
    assert patch.apply(p)['success']
    assert spawn_owner(p.read_bytes(),source,make_index,existing, fields={('SPAWN','InfantryFromWarhead'): True})==expected


def test_lifecycle_and_conflicts(tmp_path):
    from launcher_lib.core.patch import animation_infantry_owner as patch
    p=tmp_path/'game.exe';shutil.copyfile(SOURCE,p)
    assert patch.apply(p)['success']
    installed=p.read_bytes()
    assert patch.is_applied(p)
    assert patch.apply(p)['patches_applied']==0
    assert p.read_bytes()==installed
    assert patch.remove(p)['success']
    assert spawn_owner(p.read_bytes())==(0,[CIVILIAN])
    assert patch.apply(p)['success']
    assert p.read_bytes()==installed
    for va in [0x469C93,0x424988]:
        raw=bytearray(SOURCE.read_bytes());pe=pefile.PE(data=raw)
        raw[pe.get_offset_from_rva(va-0x400000)]^=1
        p.write_bytes(raw)
        assert not patch.apply(p)['success']
        assert p.read_bytes()==raw
    raw=bytearray(installed);pe=pefile.PE(data=raw)
    sec=next(s for s in pe.sections if s.Name.rstrip(b'\0')==patch.SECTION_NAME)
    raw[sec.PointerToRawData+12]^=1
    p.write_bytes(raw)
    assert not patch.is_applied(p)
    assert not patch.apply(p)['success']
    assert not patch.remove(p)['success']
    assert p.read_bytes()==raw


def test_launcher_combination_and_opt_out(tmp_path):
    from launcher_lib.core.patch import animation_infantry_owner as patch
    from launcher_lib.core.patch.patch_exe import PatchExe, DEFAULT_PATCH_LIST
    class Config(dict):
        def set(self,k,v): self[k]=v
        def save_if_dirty(self): pass
    p=tmp_path/'game.exe';shutil.copyfile(SOURCE,p)
    cfg=Config(patch_list=[*DEFAULT_PATCH_LIST, patch.NAME])
    manager=PatchExe(str(p),cfg)
    assert manager.ensure(),manager.last_error
    fields = {('SPAWN','InfantryFromWarhead'): True}
    assert spawn_owner(p.read_bytes(), fields=fields)==(HOUSE,[HOUSE])
    cfg['patch_list'].remove(patch.NAME)
    assert manager.ensure(),manager.last_error
    assert spawn_owner(p.read_bytes(), fields=fields)==(0,[CIVILIAN])


def mutation_owner(raw, has_attacker):
    """Run native mutation's owner setter and palette logic, without stubs."""
    pe=pefile.PE(data=raw)
    u=Uc(UC_ARCH_X86,UC_MODE_32)
    u.mem_map(0x400000,(pe.OPTIONAL_HEADER.SizeOfImage+4095)&~4095)
    u.mem_write(0x400000,pe.get_memory_mapped_image())
    u.mem_map(0x20000000,0x40000)
    def put(a,v): u.mem_write(a,struct.pack('<I',v))
    anim,attacker,stack=0x20007000,0x20002000,0x2003E000
    put(attacker+0x21C,HOUSE)
    put(stack+0xE0,attacker if has_attacker else 0)
    put(stack+0xEC,HOUSE)
    put(HOUSE+0x16054,0)
    put(0xB054D4,0x20009000);put(0x20009000,0x2000A000)
    put(0x2000A000+0x30C,0x2000B000)
    u.reg_write(UC_X86_REG_ESP,stack);u.reg_write(UC_X86_REG_EDI,anim)
    u.emu_start(0x518A96,0x518AFF,count=1000)
    assert u.reg_read(UC_X86_REG_EIP)==0x518AFF
    return struct.unpack('<I',u.mem_read(anim+0x180,4))[0]


@pytest.mark.parametrize('has_attacker',[True,False])
def test_real_mutation_already_preserves_attacker_or_source_house(tmp_path,has_attacker):
    from launcher_lib.core.patch import animation_infantry_owner as patch
    assert mutation_owner(SOURCE.read_bytes(),has_attacker)==HOUSE
    p=tmp_path/'game.exe';shutil.copyfile(SOURCE,p)
    assert patch.apply(p)['success']
    assert mutation_owner(p.read_bytes(),has_attacker)==HOUSE
