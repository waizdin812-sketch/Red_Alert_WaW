from pathlib import Path
import struct
import pytest
from unicorn import Uc,UC_ARCH_X86,UC_MODE_32,UC_HOOK_CODE
from unicorn.x86_const import *
from launcher_lib.core.patch import build_limit_bonus as patch
from launcher_lib.core.patch.fix_rng import _va_offset
ROOT=Path(__file__).resolve().parents[1]

@pytest.mark.parametrize('site',list(patch.SITES))
def test_native_hook_registers_and_flags(site):
 e=Uc(UC_ARCH_X86,UC_MODE_32);e.mem_map(0x10000000,0x20000);e.mem_map(0x2000000,0x10000)
 blob,entries=patch.build_payload(0x10000000);e.mem_write(0x10000000,blob)
 e.mem_map(site&~0xfff,0x2000)
 regs=[UC_X86_REG_EAX,UC_X86_REG_ECX,UC_X86_REG_EDX,UC_X86_REG_EBX,UC_X86_REG_ESP,UC_X86_REG_EBP,UC_X86_REG_ESI,UC_X86_REG_EDI]
 values=[2,0x22,0x33,0x44,0x2008000,0x66,0x77,0x88]
 for r,v in zip(regs,values):e.reg_write(r,v)
 e.reg_write(UC_X86_REG_EFLAGS,0x202);e.mem_write(values[4]+0x10,struct.pack('<I',0x99))
 typ,house,dest=patch.SITES[site]
 def hook(em,a,size,data):
  if a==0x10000000+patch.payload.META['exports']['effective_limit']:
   sp=em.reg_read(UC_X86_REG_ESP)
   assert int.from_bytes(em.mem_read(sp+4,4),'little')==values[patch.REG[typ]]
   assert int.from_bytes(em.mem_read(sp+8,4),'little')==(0x99 if house=='stack' else values[patch.REG[house]])
   ret=int.from_bytes(em.mem_read(sp,4),'little');em.reg_write(UC_X86_REG_EAX,3);em.reg_write(UC_X86_REG_ECX,0xdead);em.reg_write(UC_X86_REG_EDX,0xbeef);em.reg_write(UC_X86_REG_ESP,sp+4);em.reg_write(UC_X86_REG_EIP,ret)
 e.hook_add(UC_HOOK_CODE,hook);e.emu_start(entries[str(site)],site+6,count=100)
 for i,r in enumerate(regs):assert e.reg_read(r)==(3 if dest!='cmp' and i==patch.REG[dest] else values[i])
 flags=e.reg_read(UC_X86_REG_EFLAGS)
 assert flags&0x200
 if dest=='cmp':assert flags&0x80 and flags&1 and not flags&0x40
 else:assert flags==0x202

def test_patch_lifecycle(tmp_path):
 p=tmp_path/'game.exe';p.write_bytes((ROOT/'gamemd.exe').read_bytes())
 assert patch.apply(p)['success'];data=p.read_bytes();assert patch.is_applied(p)
 assert patch.apply(p)['patches_applied']==0;assert p.read_bytes()==data
 assert patch.remove(p)['success'];assert not patch.is_applied(p)
 assert patch.apply(p)['success'];assert p.read_bytes()==data

@pytest.mark.parametrize('site',list(patch.HOOKS))
def test_conflict_refused(tmp_path,site):
 p=tmp_path/'game.exe';data=bytearray((ROOT/'gamemd.exe').read_bytes());data[_va_offset(data,site)]^=0x55;p.write_bytes(data)
 assert not patch.apply(p)['success'];assert p.read_bytes()==data

@pytest.mark.parametrize('base,bonuses,missions,expected',[(1,[2],[0],3),(1,[2,2],[0,0],5),(1,[2],[18],1),(1,[2],[19],1),(1,[-2],[0],1),(0,[2],[0],0),(-1,[2],[0],-1),(2147483646,[2],[0],2147483647)])
def test_real_payload(base,bonuses,missions,expected):
 e=Uc(UC_ARCH_X86,UC_MODE_32);e.mem_map(0x10000000,0x10000);e.mem_write(0x10000000,patch.payload.IMAGE)
 e.mem_map(0x800000,0x100000);e.mem_map(0x500000,0x100000);e.mem_map(0x2000000,0x20000)
 def put(a,v):e.mem_write(a,struct.pack('<I',v&0xffffffff))
 typ,house,vec,ini,stack=0x2000000,0x2002000,0x2004000,0x2005000,0x201f000
 put(typ+0x3b8,base);e.mem_write(typ+0x24,b'TANY\0');put(0x887048,ini);put(house+0x78,len(bonuses));put(house+0x6c,vec)
 for i,(bonus,mission) in enumerate(zip(bonuses,missions)):
  b=0x2006000+i*0x2000;bt=b+0x1000;put(vec+i*4,b);put(b+0x21c,house);e.mem_write(b+0x90,b'\1');put(b+0x6c,100);put(b+0xac,mission);put(b+0x520,bt);e.mem_write(bt+0x24,('B'+str(i)).encode()+b'\0')
 calls=[]
 def hook(em,a,size,data):
  if a==0x5276d0:
   sp=em.reg_read(UC_X86_REG_ESP);section=int.from_bytes(em.mem_read(sp+4,4),'little');key=int.from_bytes(em.mem_read(sp+8,4),'little')
   assert bytes(em.mem_read(key,21)).split(b'\0')[0]==b'BuildLimitBonus.TANY'
   idx=int(chr(em.mem_read(section+1,1)[0]));calls.append(idx);em.reg_write(UC_X86_REG_EAX,bonuses[idx]&0xffffffff);ret=int.from_bytes(em.mem_read(sp,4),'little');em.reg_write(UC_X86_REG_ESP,sp+16);em.reg_write(UC_X86_REG_EIP,ret)
 e.hook_add(UC_HOOK_CODE,hook);put(stack,0x2005100);put(stack+4,typ);put(stack+8,house);e.reg_write(UC_X86_REG_ESP,stack)
 e.emu_start(0x10000000+patch.payload.META['exports']['effective_limit'],0x2005100,count=10000)
 assert e.reg_read(UC_X86_REG_EAX)==expected&0xffffffff
