import importlib
import shutil
import struct
from pathlib import Path
import pefile
import pytest
from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE
from unicorn.x86_const import *

from patch_audit_baseline import baseline
SOURCE = baseline()


def evaluate(raw,cloaked,score,valid=True,disguised_building=False):
    pe=pefile.PE(data=raw)
    u=Uc(UC_ARCH_X86,UC_MODE_32)
    u.mem_map(0x400000,(pe.OPTIONAL_HEADER.SizeOfImage+4095)&~4095)
    u.mem_write(0x400000,pe.get_memory_mapped_image())
    u.mem_map(0x20000000,0x10000)
    obj,vt,stack=0x20001000,0x20002000,0x20008000
    def put(a,v): u.mem_write(a,struct.pack('<I',v))
    put(obj,vt);put(obj+0x220,2 if cloaked else 0)
    put(vt+0x2C,vt+0x100)
    u.mem_write(vt+0x100,b'\xb8'+struct.pack('<I',6 if disguised_building else 15)+b'\xc3')
    u.mem_write(obj+0x6ED,bytes([15 if disguised_building else 0]))
    put(stack+0x18,100)
    u.mem_write(stack+0x13,bytes([valid]))
    calls=[]
    def random_hook(uc,addr,size,_):
        if addr==0x65C7E0:
            sp=uc.reg_read(UC_X86_REG_ESP)
            calls.append(1)
            uc.reg_write(UC_X86_REG_EAX,110)
            uc.reg_write(UC_X86_REG_EIP,struct.unpack('<I',uc.mem_read(sp,4))[0])
            uc.reg_write(UC_X86_REG_ESP,sp+12)
    u.hook_add(UC_HOOK_CODE,random_hook)
    u.reg_write(UC_X86_REG_EBX,obj)
    u.reg_write(UC_X86_REG_ESI,score)
    u.reg_write(UC_X86_REG_ESP,stack)
    stop=0x50CFD9 if valid else 0x50D08A
    u.emu_start(0x50CF8C,stop,count=1000)
    assert u.reg_read(UC_X86_REG_EIP)==stop
    return u.reg_read(UC_X86_REG_ESI),calls


def test_baseline_cloak_replaces_low_score_with_random_best_plus_ten():
    assert evaluate(SOURCE.read_bytes(),True,2)==(110,[1])
    assert evaluate(SOURCE.read_bytes(),False,2)==(2,[])


@pytest.mark.parametrize('score',[2,50,150])
def test_cloak_does_not_change_normal_score(tmp_path,score):
    patch=importlib.import_module('launcher_lib.core.patch.ai_superweapon_targeting')
    p=tmp_path/'game.exe';shutil.copyfile(SOURCE,p)
    assert patch.apply(p)['success']
    assert evaluate(p.read_bytes(),True,score)==(score,[])
    assert evaluate(p.read_bytes(),False,score)==(score,[])
    assert evaluate(p.read_bytes(),False,score,disguised_building=True)==(score,[])
    assert evaluate(p.read_bytes(),True,score,valid=False)==(score,[])


def test_lifecycle_and_reject_context_conflict(tmp_path):
    from launcher_lib.core.patch import ai_superweapon_targeting as patch
    p=tmp_path/'game.exe';shutil.copyfile(SOURCE,p)
    assert patch.apply(p)['success']
    installed=p.read_bytes()
    assert patch.is_applied(p)
    assert patch.apply(p)['patches_applied']==0
    assert p.read_bytes()==installed
    assert patch.remove(p)['success']
    assert evaluate(p.read_bytes(),True,2)==(110,[1])
    assert patch.apply(p)['success']
    assert p.read_bytes()==installed
    raw=bytearray(SOURCE.read_bytes());pe=pefile.PE(data=raw)
    raw[pe.get_offset_from_rva(0x50CF93-0x400000)]^=1
    p.write_bytes(raw)
    assert not patch.apply(p)['success']
    assert p.read_bytes()==raw


def test_launcher_combination_and_opt_out(tmp_path):
    from launcher_lib.core.patch import ai_superweapon_targeting as patch
    from launcher_lib.core.patch.patch_exe import PatchExe,DEFAULT_PATCH_LIST
    class Config(dict):
        def set(self,k,v): self[k]=v
        def save_if_dirty(self): pass
    p=tmp_path/'game.exe';shutil.copyfile(SOURCE,p)
    assert patch.NAME in DEFAULT_PATCH_LIST
    cfg=Config(patch_list=list(DEFAULT_PATCH_LIST))
    manager=PatchExe(str(p),cfg)
    assert manager.ensure(),manager.last_error
    assert patch.is_applied(p)
    cfg['patch_list'].remove(patch.NAME)
    assert manager.ensure(),manager.last_error
    assert not patch.is_applied(p)
