"""Execute generated x86 attribution bridges, with explicit native-call stubs."""
import shutil
import struct
from pathlib import Path

import pefile
import pytest
from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE
from unicorn.x86_const import *
from launcher_lib.core.patch import animation_damage_record as patch
from launcher_lib.core.patch import animation_damage_record_payload as payload
from animation_rules_fixture import install_unit_rules

ROOT = Path(__file__).resolve().parents[2] / 'NP2_compiler/base'


class Machine:
    def __init__(self):
        self.uc = Uc(UC_ARCH_X86, UC_MODE_32)
        pe = pefile.PE(str(ROOT/'gamemd.exe'))
        self.uc.mem_map(0x400000, (pe.OPTIONAL_HEADER.SizeOfImage+4095)&~4095)
        self.uc.mem_write(0x400000, pe.get_memory_mapped_image())
        self.base = 0x1000000
        self.uc.mem_map(self.base, 0x10000)
        code, self.entries = payload.build(self.base)
        self.uc.mem_write(self.base, code)
        self.uc.mem_map(0x20000000, 0x20000)
        self.uc.mem_map(0x30000000, 0x20000)
        self.anim, self.unit, self.house, self.victim = 0x20001000, 0x20002000, 0x20003000, 0x20004000
        self.rad, self.cell, self.vtable = 0x20005000, 0x20006000, 0x20007000
        self.stop = 0x20000100
        self.sp = 0x30010000
        self.calls = []
        self.w(0xA8EC7C, 0x20008000); self.w(0xA8EC88, 1); self.w(0x20008000, self.unit)
        self.w(self.unit+0x10, 123); self.w(self.unit+0x6c, 100)
        self.uc.mem_write(self.unit+0x90, b'\x01')
        self.w(self.unit+0x21c, self.house); self.w(self.house+0x30, 0)
        self.w(0xA8022C, 0x20009000); self.w(0xA80238, 1); self.w(0x20009000, self.house)
        self.w(self.anim+0xd0, 123); self.w(self.anim+0x124, 0xAD020001)
        self.w(self.rad, 0x7f0810); self.w(self.rad+0x18,123)
        self.uc.mem_write(self.rad+0x21, b'\x01\x00\xd8')
        self.w(self.cell+0x14c,self.rad)
        self.w(self.victim,self.vtable);self.w(self.vtable+0x48,0x20000200)
        self.w(self.vtable+0x16c,0x20000300)
        self.uc.hook_add(UC_HOOK_CODE, self.hook)

    def w(self,a,v): self.uc.mem_write(a,struct.pack('<I',v&0xffffffff))
    def r(self,a): return struct.unpack('<I',self.uc.mem_read(a,4))[0]
    def ret(self,value,args):
        sp=self.uc.reg_read(UC_X86_REG_ESP)
        self.uc.reg_write(UC_X86_REG_EAX,value)
        self.uc.reg_write(UC_X86_REG_EIP,self.r(sp))
        self.uc.reg_write(UC_X86_REG_ESP,sp+4+args)

    def hook(self,u,a,size,_):
        if a==0x20000200:
            sp=u.reg_read(UC_X86_REG_ESP);out=self.r(sp+4)
            u.mem_write(out,struct.pack('<iii',256,256,0));self.ret(out,4)
        elif a==0x565730:self.ret(self.cell,4)
        elif a in (0x489280,0x20000300):
            sp=u.reg_read(UC_X86_REG_ESP)
            n=4 if a==0x489280 else 7
            self.calls.append([self.r(sp+4+4*i) for i in range(n)])
            self.ret(0,n*4)

    def run(self,name, args):
        self.w(self.sp,self.stop)
        for i,v in enumerate(args):self.w(self.sp+4*i,v)
        self.uc.reg_write(UC_X86_REG_ESP,self.sp)
        self.uc.reg_write(UC_X86_REG_ESI,self.anim if name=='anim_damage' else self.victim)
        self.uc.reg_write(UC_X86_REG_EAX,self.vtable)
        self.uc.reg_write(UC_X86_REG_EFLAGS,0x202)
        end={'anim_damage':0x42464c,'rad_damage':0x4da62f}[name]
        self.uc.emu_start(self.entries[name],end,count=2000)
        assert self.uc.reg_read(UC_X86_REG_EIP)==end


@pytest.mark.parametrize('name',['anim_damage','rad_damage'])
@pytest.mark.parametrize('alive',[True,False])
def test_delayed_damage_passes_live_source_and_original_house(name,alive):
    m=Machine()
    if not alive:m.w(0xA8EC88,0)
    # At the overwritten CALL, arguments are already on the stack.
    args=[0,0x2000a000,1,0] if name=='anim_damage' else [0x2000a000,0,0x2000b000,0,0,1,0]
    m.run(name,args)
    call=m.calls[-1]
    assert call[0 if name=='anim_damage' else 3]==(m.unit if alive else 0)
    assert call[3 if name=='anim_damage' else 6]==m.house
    assert m.uc.reg_read(UC_X86_REG_ESP)==m.sp+len(args)*4

def test_installer_idempotence_and_corruption(tmp_path):
    target=tmp_path/'game.exe';shutil.copyfile(ROOT/'gamemd.exe',target)
    result=patch.apply(target);assert result['success'],result
    data=target.read_bytes();assert patch.is_applied(target)
    assert patch.apply(target)['patches_applied']==0
    assert target.read_bytes()==data
    altered=bytearray(data);off=patch._va_offset(altered,0x424647);altered[off]=0x90
    target.write_bytes(altered)
    assert not patch.is_applied(target)
    assert not patch.apply(target)['success']


@pytest.mark.parametrize('name',['bullet','bullet_update','anim','bounce'])
def test_scope_restores_nested_context_and_nonvolatile_registers(name):
    m=Machine();u=m.uc;ctx=m.base+0xf000
    m.w(ctx,777);m.w(ctx+4,888)
    obj=m.anim
    if name.startswith('bullet'):
        m.w(obj+0x18,123); u.mem_write(obj+0x21,b'\x01\x00\xd8')
    m.w(m.sp,m.stop);m.w(m.sp+4,0x2000a000)
    u.reg_write(UC_X86_REG_ESP,m.sp);u.reg_write(UC_X86_REG_ECX,obj)
    u.reg_write(UC_X86_REG_ESI,0x11223344);u.reg_write(UC_X86_REG_EDI,0x55667788)
    body=m.entries[name+'_body']
    def stub(engine,a,size,_):
        if a==body:
            assert m.r(ctx)==123 and m.r(ctx+4)==0xAD020001
            # Simulate a nested scope that returns with the current values.
            m.ret(0x1234,4 if name=='bullet' else 0)
    u.hook_add(UC_HOOK_CODE,stub)
    u.emu_start(m.entries[name+'_scope'],m.stop,count=1000)
    assert m.r(ctx)==777 and m.r(ctx+4)==888
    assert u.reg_read(UC_X86_REG_EAX)==0x1234
    assert u.reg_read(UC_X86_REG_ESI)==0x11223344
    assert u.reg_read(UC_X86_REG_EDI)==0x55667788
    assert u.reg_read(UC_X86_REG_ESP)==m.sp+(8 if name=='bullet' else 4)


def test_radiation_crc_uses_site_and_preserves_callee_saved_registers():
    m=Machine();u=m.uc;calls=[]
    def stub(engine,a,size,_):
        if a in (0x410410,0x4a1d50):
            sp=engine.reg_read(UC_X86_REG_ESP)
            calls.append((a,engine.reg_read(UC_X86_REG_ECX),m.r(sp+4)))
            m.ret(0,4)
    u.hook_add(UC_HOOK_CODE,stub)
    m.w(m.sp,m.stop);m.w(m.sp+4,0x2000c000)
    u.reg_write(UC_X86_REG_ESP,m.sp);u.reg_write(UC_X86_REG_ECX,m.rad)
    u.reg_write(UC_X86_REG_ESI,0x12345678);u.reg_write(UC_X86_REG_EDI,0x23456789)
    u.emu_start(m.entries['rad_crc'],m.stop,count=1000)
    assert calls==[(0x410410,m.rad,0x2000c000),
                   (0x4a1d50,0x2000c000,123),(0x4a1d50,0x2000c000,1)]
    assert u.reg_read(UC_X86_REG_ESI)==0x12345678
    assert u.reg_read(UC_X86_REG_EDI)==0x23456789
    assert u.reg_read(UC_X86_REG_ESP)==m.sp+8


def test_fired_bullet_keeps_house_after_owner_pointer_cleared():
    m=Machine();u=m.uc;obj=m.anim;ctx=m.base+0xf000
    m.w(obj+0x18,123);u.mem_write(obj+0x21,b'\x01\x00\xd8')
    m.w(obj+0xb0,0);m.w(m.sp,m.stop);m.w(m.sp+4,0x2000a000)
    u.reg_write(UC_X86_REG_ESP,m.sp);u.reg_write(UC_X86_REG_ECX,obj)
    def body(engine,a,size,_):
        if a==m.entries['bullet_body']:
            assert m.r(ctx)==123 and m.r(ctx+4)==0xad020001
            m.ret(0,4)
    u.hook_add(UC_HOOK_CODE,body)
    u.emu_start(m.entries['bullet_scope'],m.stop,count=1000)
    assert u.reg_read(UC_X86_REG_ESP)==m.sp+8


def test_registry_and_other_patch_orders(tmp_path):
    from launcher_lib.core.patch import fix_invisible, fix_rng, ini_auto_loading, jumpover_list
    from launcher_lib.core.patch.patch_exe import PATCHES
    assert PATCHES['animation_damage_record'] is patch
    for reverse in (False,True):
        target=tmp_path/('game%s.exe'%reverse);shutil.copyfile(ROOT/'gamemd.exe',target)
        features=[jumpover_list,fix_rng,ini_auto_loading,fix_invisible,patch]
        if reverse:features.reverse()
        for feature in features:
            result=feature.apply(target);assert result['success'],(feature.NAME,result)
        assert all(feature.is_applied(target) for feature in features)


@pytest.mark.parametrize('installed', [False, True])
def test_interior_signature_mismatch_is_rejected(tmp_path, installed):
    target = tmp_path / 'game.exe'
    shutil.copyfile(ROOT / 'gamemd.exe', target)
    if installed:
        assert patch.apply(target)['success']
    data = bytearray(target.read_bytes())
    off = patch._va_offset(data, 0x469140)
    data[off] ^= 1
    target.write_bytes(data)
    assert not patch.is_applied(target)
    assert not patch.apply(target)['success']
    assert target.read_bytes() == data


def test_bullet_crc_includes_persistent_source():
    m = Machine(); u = m.uc; calls = []
    m.w(m.rad, 0x7e46e4)
    def stub(engine, a, size, _):
        if a in (0x410410, 0x4a1d50):
            sp = engine.reg_read(UC_X86_REG_ESP)
            calls.append((a, engine.reg_read(UC_X86_REG_ECX), m.r(sp+4)))
            m.ret(0, 4)
    u.hook_add(UC_HOOK_CODE, stub)
    m.w(m.sp, 0x2000c000)
    u.reg_write(UC_X86_REG_ESP, m.sp)
    u.reg_write(UC_X86_REG_ECX, m.rad)
    u.reg_write(UC_X86_REG_ESI, m.rad)
    u.reg_write(UC_X86_REG_EDI, 0x2000c000)
    u.emu_start(m.entries['bullet_crc'], 0x5f625e, count=1000)
    assert calls == [(0x410410, m.rad, 0x2000c000),
                     (0x4a1d50, 0x2000c000, 123), (0x4a1d50, 0x2000c000, 1)]
    assert u.reg_read(UC_X86_REG_ESP) == m.sp+4


@pytest.mark.parametrize('name', ['anim_damage', 'rad_damage'])
def test_unowned_damage_does_not_invent_source(name):
    m = Machine()
    m.w(m.anim+0x124, 0)
    m.uc.mem_write(m.rad+0x23, b'\x00')
    args = ([0, 0x2000a000, 1, 0] if name == 'anim_damage'
            else [0x2000a000, 0, 0x2000b000, 0, 0, 1, 0])
    m.run(name, args)
    assert m.calls[-1] == args


def test_bounce_damage_keeps_source_and_house():
    m = Machine(); u = m.uc
    args = [0x2000a000, 0, 0x2000b000, 0, 0, 1, 0]
    for i, value in enumerate(args): m.w(m.sp+4*i, value)
    u.reg_write(UC_X86_REG_ESP, m.sp)
    u.reg_write(UC_X86_REG_EBP, m.anim)
    u.reg_write(UC_X86_REG_EDX, m.vtable)
    u.emu_start(m.entries['bounce_damage'], 0x423a83, count=2000)
    assert m.calls[-1][3] == m.unit
    assert m.calls[-1][6] == m.house
    assert u.reg_read(UC_X86_REG_ESP) == m.sp+28


@pytest.mark.parametrize('fields,enabled', [
    ({}, False), ({('EXP','AnimeFromWarhead'):False}, False),
    ({('OTHER','AnimationDamageRecord'):True}, False),
    ({('FIRER','AnimationInfantryOwner'):True}, False),
    ({('EXP','AnimeFromWarhead'):True}, True),
])
def test_animation_type_controls_delayed_damage(fields, enabled):
    m = Machine(); u = m.uc
    install_unit_rules(u, m.unit, fields)
    m.w(m.anim+0xc8, 0x20017000)
    u.mem_write(0x20017024,b'EXP\0')
    bullet = 0x20016000
    u.reg_write(UC_X86_REG_ECX, bullet); u.reg_write(UC_X86_REG_ESI, m.unit)
    u.reg_write(UC_X86_REG_ESP, m.sp)
    u.emu_start(m.entries['bullet_construct'], 0x466507, count=500)
    assert m.r(bullet+0xb0) == m.unit
    assert m.r(bullet+0x18) == 123
    assert u.mem_read(bullet+0x23, 1)[0] == 0xd8
    m.w(m.anim+0x124, 0); m.w(m.anim+0xd0, 0)
    def impact(engine, address, size, data):
        if address == m.entries['bullet_body']:
            engine.reg_write(UC_X86_REG_ESI, m.anim)
            engine.reg_write(UC_X86_REG_EAX, 0)
            engine.reg_write(UC_X86_REG_EIP, m.entries['anim_init'])
        elif address == 0x421efa:
            m.ret(0,4)
    u.hook_add(UC_HOOK_CODE, impact)
    u.reg_write(UC_X86_REG_ECX, bullet); m.w(m.sp, m.stop)
    u.emu_start(m.entries['bullet_scope'], m.stop, count=1000)
    assert m.r(m.anim+0x124) == (0xad020001 if enabled else 0)
    args = [0, 0x2000a000, 1, 0]
    m.run('anim_damage', args)
    assert m.calls[-1] == ([m.unit, args[1], 1, m.house] if enabled else args)


def test_old_unconditional_save_markers_do_not_award_damage():
    m = Machine()
    m.w(m.anim+0x124,0xad000001); m.uc.mem_write(m.rad+0x23,b'\xd7')
    for name,args in [('anim_damage',[0,0x2000a000,1,0]),
                      ('rad_damage',[0x2000a000,0,0x2000b000,0,0,1,0])]:
        m.run(name,args)
        assert m.calls[-1] == args
