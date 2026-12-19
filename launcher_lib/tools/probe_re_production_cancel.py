"""Test production/cancel hypotheses on current PE, without changing EXE."""
import argparse,hashlib,json,struct
from pathlib import Path
import capstone,pefile
from unicorn import Uc,UC_ARCH_X86,UC_MODE_32,UC_HOOK_CODE
from unicorn.x86_const import *
from export_infantry_pe_evidence import EXPECTED_SHA256

def main():
 p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);a=p.parse_args()
 if a.output.exists():p.error('Refusing overwrite')
 raw=Path('gamemd.exe').read_bytes();assert hashlib.sha256(raw).hexdigest()==EXPECTED_SHA256
 pe=pefile.PE(data=raw,fast_load=True);im=pe.get_memory_mapped_image();base=pe.OPTIONAL_HEADER.ImageBase;cases=[]
 def setup():
  u=Uc(UC_ARCH_X86,UC_MODE_32);u.mem_map(base,(max(len(im),pe.OPTIONAL_HEADER.SizeOfImage)+4095)&~4095);u.mem_write(base,im);u.mem_map(0x20000000,0x50000);u.mem_map(0x30000000,0x10000);u.reg_write(UC_X86_REG_ESP,0x30008000)
  return u
 def w(u,x,v):u.mem_write(x,struct.pack('<I',v&0xffffffff))
 def r(u,x):return struct.unpack('<I',bytes(u.mem_read(x,4)))[0]
 def ret(u,value,n):
  sp=u.reg_read(UC_X86_REG_ESP);u.reg_write(UC_X86_REG_EAX,value&0xffffffff);u.reg_write(UC_X86_REG_EIP,r(u,sp));u.reg_write(UC_X86_REG_ESP,sp+4+n)
 fac=0x20001000;target=0x20003000;arr=0x20004000;vt=0x20005000;rules=0x20010000
 for allmode in (0,1):
  for initial in ([target,target,0x20003100,target],[],[0x20003100]):
   u=setup();w(u,fac+0x40,vt);w(u,vt+0x10,0x20006000);w(u,fac+0x44,arr);w(u,fac+0x50,len(initial));w(u,fac+0x58,0x20007000)
   for i,v in enumerate(initial):w(u,arr+i*4,v)
   sp=u.reg_read(UC_X86_REG_ESP);w(u,sp+0x28,allmode);u.reg_write(UC_X86_REG_ESI,fac);u.reg_write(UC_X86_REG_EBX,156);u.reg_write(UC_X86_REG_EBP,40);u.reg_write(UC_X86_REG_ECX,0);finds=[]
   def hook(e,pc,size,data):
    if pc in (0x4fab35,0x4fabee,0x4fac9b):e.emu_stop()
    elif pc==0x48dcd0:ret(e,target,0)
    elif pc==0x20006000:
     pointer=r(e,e.reg_read(UC_X86_REG_ESP)+4);value=r(e,pointer);q=[r(e,arr+i*4) for i in range(r(e,fac+0x50))];idx=q.index(value) if value in q else -1;finds.append(idx);ret(e,idx,4)
    elif pc==0x6abc60:ret(e,0,4)
    elif pc==0x6a60a0:ret(e,0,4)
   u.hook_add(UC_HOOK_CODE,hook);u.emu_start(0x4faac5,0x4fac9c,count=10000)
   final=[r(u,arr+i*4) for i in range(r(u,fac+0x50))];expected=list(initial)
   if allmode:expected=[x for x in expected if x!=target]
   elif target in expected:expected.remove(target)
   assert final==expected and r(u,fac+0x58)==0x20007000
   cases.append(dict(kind='cancel_queue',allmode=allmode,initial=initial,final=final,find_indexes=finds,end=hex(u.reg_read(UC_X86_REG_EIP)),object_preserved=True,passed=True))
 for bulk in (0,1):
  for clicks in (0,1,5,255):
   for count in (0,1):
    u=setup();w(u,0x8871e0,rules);u.mem_write(rules+0x19f9,bytes([clicks]));w(u,fac+0x50,count);sp=u.reg_read(UC_X86_REG_ESP);u.mem_write(sp+0x38,bytes([bulk]));w(u,sp+0x34,0);u.reg_write(UC_X86_REG_ESI,fac);u.reg_write(UC_X86_REG_EBP,target);u.reg_write(UC_X86_REG_EDI,0x20020000);calls=[]
    def hook(e,pc,size,data):
     if pc in (0x4fa5d6,0x4fa5e5,0x4fa5ec,0x4fa61e,0x4fa6bb):e.emu_stop()
     elif pc==0x4c9c70:calls.append([r(e,e.reg_read(UC_X86_REG_ESP)+n) for n in (4,8,12)]);ret(e,1,12)
    u.hook_add(UC_HOOK_CODE,hook);u.emu_start(0xb9eeb0,0xb9ef60,count=15000)
    expected=1 if not bulk or clicks==0 else clicks;assert len(calls)==expected
    cases.append(dict(kind='bulk_count',bulk=bulk,clicks_num=clicks,queue_count=count,demand_calls=len(calls),end=hex(u.reg_read(UC_X86_REG_EIP)),passed=True))
 for entry in (0x6ab204,0x6ab236):
  for count in (127,128):
   u=setup();packet=0x20008000;u.mem_write(packet,bytes(range(111)));w(u,0xa802c8,count);w(u,0xa802d0,0);u.reg_write(UC_X86_REG_EAX,packet);w(u,0x7e1530,0x20006000)
   def hook(e,pc,size,data):
    if pc==0x6ab28f:e.emu_stop()
    elif pc==0x20006000:ret(e,1234,0)
   u.hook_add(UC_HOOK_CODE,hook);u.emu_start(entry,0x6ab28f,count=300)
   after=r(u,0xa802c8);accepted=count<128;assert after==count+int(accepted)
   if accepted:assert bytes(u.mem_read(0xa802d4,111))==bytes(range(111))
   cases.append(dict(kind='outgoing_capacity',entry=hex(entry),before=count,after=after,accepted=accepted,passed=True))
 for vtable,type_offset,counter,naval in [(0x7f5c70,0x6c4,0x160d8,0),(0x7f5c70,0x6c4,0x160dc,1),(0x7eb058,0x6c0,0x160e0,0)]:
  for initial in (0,1,2):
   u=setup();obj=0x20007000;house=0x20020000;w(u,obj,vtable);w(u,obj+0x21c,house);w(u,obj+type_offset,target);u.mem_write(target+0xcce,bytes([naval]));w(u,house+counter,initial);u.reg_write(UC_X86_REG_ECX,obj)
   u.emu_start(0xc2efb4,0x4ca00d,count=1000);value=r(u,house+counter)
   assert value==max(0,initial-1) and u.reg_read(UC_X86_REG_ECX)==obj
   cases.append(dict(kind='abandon_counter_real_virtuals',vtable=hex(vtable),naval=naval,counter=hex(counter),before=initial,after=value,passed=True))
 dec=capstone.Cs(capstone.CS_ARCH_X86,capstone.CS_MODE_32);windows=[]
 for start,end in [(0x6ab1d9,0x6ab28f),(0xb9ee00,0xb9ee27),(0xb9ee80,0xb9eea7),(0xb9eeb0,0xb9ef60),(0xc3105b,0xc3107b),(0x4faac5,0x4fabc4),(0x4ca620,0x4ca663),(0xc2efb4,0xc2f07b),(0x746e20,0x746e26),(0x741490,0x741497),(0x523340,0x523346),(0x51faf0,0x51faf7)]:
  if end-start>0x1000:end=0x4fabc4
  bs=pe.get_data(start-base,end-start);windows.append(dict(start=hex(start),bytes=bs.hex(),instructions=[dict(va=hex(i.address),bytes=i.bytes.hex(),text=i.mnemonic+' '+i.op_str) for i in dec.disasm(bs,start)]))
 out=dict(binary_sha256=EXPECTED_SHA256,producer_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),cases=cases,windows=windows,rule_key=dict(address='0xba56c2',value=pe.get_data(0xba56c2-base,30).split(b'\x00')[0].decode()),limitations=['Player frequency hypothesis is unconfirmed.','Cancel queue test stops before cancel-active-object branch; lookup helper stubbed; real removal and caller loop run.','Bulk DemandProduction is stubbed successful, proves iteration counts not full object lifecycle.','No multiplayer replay, no RNG divergence reproduced, no clean-original binary supplied.'])
 a.output.write_text(json.dumps(out,indent=2),encoding='utf-8');print(json.dumps(dict(passed=len(cases),output=str(a.output))))
if __name__=='__main__':main()
