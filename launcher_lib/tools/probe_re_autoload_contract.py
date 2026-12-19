"""Audit actual installed AutoLoad payload with explicit native API boundaries."""
import argparse, hashlib, json, struct, sys
from pathlib import Path
import pefile
from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE
from unicorn.x86_const import *
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from launcher_lib.core.patch import ini_auto_loading, ini_auto_loading_payload as payload
from export_infantry_pe_evidence import EXPECTED_SHA256

def main():
 p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);a=p.parse_args()
 if a.output.exists():p.error('Refusing overwrite')
 raw=Path('gamemd.exe').read_bytes();sha=hashlib.sha256(raw).hexdigest();assert sha==EXPECTED_SHA256
 pe=pefile.PE(data=raw);image=pe.get_memory_mapped_image();sec=next(s for s in pe.sections if s.Name.startswith(b'.aloini'))
 entry=pe.OPTIONAL_HEADER.ImageBase+sec.VirtualAddress;expected=payload.build_stub(entry)
 assert sec.get_data()[:len(expected)]==expected and ini_auto_loading.is_applied('gamemd.exe')
 cases=[]
 for name,enabled,tokens,capacity,remove_ok in [('native_missing','', '',4,True),('disabled','no','E1',4,True),('normal',' yes ','E1, e1,UNKNOWN,E1',4,True),('zero_capacity','yes','E1,E1',0,True),('beyond_capacity','yes',','.join(['E1']*40),4,True),('remove_false','yes','E1',4,False)]:
  u=Uc(UC_ARCH_X86,UC_MODE_32);base=pe.OPTIONAL_HEADER.ImageBase
  u.mem_map(base,(max(len(image),pe.OPTIONAL_HEADER.SizeOfImage)+4095)&~4095);u.mem_write(base,image)
  u.mem_map(0x20000000,0x100000);u.mem_map(0x30000000,0x10000)
  transport,typ,owner,ini,itype,factory=0x20001000,0x20003000,0x20005000,0x20007000,0x20009000,0x2000b000
  tv,itv,pv=0x2000d000,0x2000e000,0x2000f000;stack=0x30008000
  api_type,api_create,api_remove,api_loc=0x200f0000,0x200f0010,0x200f0020,0x200f0030
  def w(addr,val):u.mem_write(addr,struct.pack('<I',val&0xffffffff))
  def r(addr):return struct.unpack('<I',bytes(u.mem_read(addr,4)))[0]
  def cstr(addr):return bytes(u.mem_read(addr,512)).split(b'\0',1)[0].decode('ascii')
  w(transport,tv);w(tv+0x84,api_type);w(transport+0x21c,owner);w(transport+0x9c,0x1234)
  u.mem_write(typ+0x24,b'TRANSPORT\0');w(typ+0x5e0,capacity);w(0x887048,ini);w(ini,0x7e1af4)
  if name=='native_missing':w(ini+4,typ+0x24);w(ini+8,0x20008000)
  w(0xa8e34c,0x2000c000);w(0xa8e358,1);w(0x2000c000,itype);w(itype,itv);w(itv+0x8c,api_create);u.mem_write(itype+0x24,b'E1\0')
  w(pv+0xd4,api_remove);w(pv+0x1b4,api_loc)
  w(factory+0x58,transport);w(factory+0x24,0x36);w(0xa8ed84,100)
  u.reg_write(UC_X86_REG_ESP,stack);u.reg_write(UC_X86_REG_ESI,transport);u.reg_write(UC_X86_REG_EBX,factory)
  created=[];removes=[];reads=[];original_calls=[]
  def hook(engine,addr,size,data):
   if addr==0x4ca1a0:original_calls.append(addr)
   if name=='native_missing' and addr==0x528a10:reads.append('native AutoLoad missing');return
   if addr not in (api_type,api_create,api_remove,api_loc,0x528a10):return
   esp=engine.reg_read(UC_X86_REG_ESP);ecx=engine.reg_read(UC_X86_REG_ECX);pop=0;ret=0
   if addr==api_type:assert ecx==transport;ret=typ
   elif addr==api_create:
    assert ecx==itype and r(esp+4)==owner;pop=4;ret=0x20010000+len(created)*0x1000;created.append(ret);w(ret,pv);u.mem_write(ret+0x14,b'\x04')
   elif addr==api_loc:
    assert ecx in created and r(esp+4)==transport+0x9c;pop=4;u.mem_write(ecx+0x9c,bytes(u.mem_read(r(esp+4),12)))
   elif addr==api_remove:assert ecx in created;removes.append(ecx);ret=int(remove_ok)
   elif addr==0x528a10:
    assert ecx==ini and cstr(r(esp+4))=='TRANSPORT';key=cstr(r(esp+8));buf=r(esp+16);cap=r(esp+20);val=enabled if key=='AutoLoad' else tokens;encoded=val.encode()[:cap-1];u.mem_write(buf,encoded+b'\0');ret=len(encoded);pop=20;reads.append(key)
   engine.reg_write(UC_X86_REG_EAX,ret);engine.reg_write(UC_X86_REG_EIP,r(esp));engine.reg_write(UC_X86_REG_ESP,esp+4+pop)
  u.hook_add(UC_HOOK_CODE,hook);u.emu_start(entry,0x4fb650,count=1000000)
  assert u.reg_read(UC_X86_REG_EIP)==0x4fb650 and u.reg_read(UC_X86_REG_ESP)==stack
  assert len(original_calls)==1 and r(factory+0x58)==0
  count=r(transport+0x114);assert count==len(created)
  assert all(r(v+0x11c)==transport for v in created)
  assert len(removes)==2*len(created)
  expected_count={'native_missing':0,'disabled':0,'normal':3,'zero_capacity':2,'beyond_capacity':32,'remove_false':1}[name];assert count==expected_count
  cases.append({'name':name,'capacity_field':capacity,'created':len(created),'passenger_count':count,'remove_returns':remove_ok,'remove_call_count':len(removes),'reads':reads,'original_completion_calls':len(original_calls),'factory_object':r(factory+0x58),'stack_preserved':True,'passed':True})
 result={'binary_sha256':sha,'payload_matches_source':True,'payload_bytes':len(expected),'payload_entry':hex(entry),'producer_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'cases':cases,'limitations':['Executes installed payload, native CompletedProduction and native AddPassenger.','Type lookup return, ReadString, CreateObject, SetLocation and passenger virtual Remove are controlled stubs. OpenTopped disabled.','Synthetic rules/types/objects; no proof these incident games used AutoLoad or these inputs.','Excess capacity and ignored Remove failure demonstrate missing checks, not multiplayer root cause.']}
 with a.output.open('x',encoding='utf-8') as f:json.dump(result,f,indent=2)
 print(json.dumps(result,indent=2))
if __name__=='__main__':main()
