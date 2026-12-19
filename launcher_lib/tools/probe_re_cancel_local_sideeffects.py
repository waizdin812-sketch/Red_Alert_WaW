"""Local sidebar pre-cancel vs remote Abandon, current PE with explicit dependencies."""
import argparse,hashlib,json,struct
from pathlib import Path
import pefile
from unicorn import Uc,UC_ARCH_X86,UC_MODE_32,UC_HOOK_CODE,UC_HOOK_MEM_WRITE
from unicorn.x86_const import *
from export_infantry_pe_evidence import EXPECTED_SHA256
def main():
 p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);a=p.parse_args()
 if a.output.exists():p.error('Refusing overwrite')
 raw=Path('gamemd.exe').read_bytes();assert hashlib.sha256(raw).hexdigest()==EXPECTED_SHA256
 pe=pefile.PE(data=raw,fast_load=True);im=pe.get_memory_mapped_image();cases=[]
 for kind,sourcevt,offset,naval,counter in [('unit',0x7f5c70,0x6c4,0,0x160d8),('naval',0x7f5c70,0x6c4,1,0x160dc),('infantry',0x7eb058,0x6c0,0,0x160e0)]:
  for local in (False,True):
   u=Uc(UC_ARCH_X86,UC_MODE_32);base=pe.OPTIONAL_HEADER.ImageBase;u.mem_map(base,(max(len(im),pe.OPTIONAL_HEADER.SizeOfImage)+4095)&~4095);u.mem_write(base,im);u.mem_map(0x20000000,0x50000);u.mem_map(0x30000000,0x10000)
   fac=0x20001000;obj=0x20002000;typ=0x20003000;ovt=0x20005000;tvt=0x20006000;house=0x20020000;ui=0x20040000;stop=0x2004f000
   def w(x,v):u.mem_write(x,struct.pack('<I',v&0xffffffff))
   def r(x):return struct.unpack('<I',bytes(u.mem_read(x,4)))[0]
   def ret(value,n=0):
    sp=u.reg_read(UC_X86_REG_ESP);u.reg_write(UC_X86_REG_EAX,value);u.reg_write(UC_X86_REG_EIP,r(sp));u.reg_write(UC_X86_REG_ESP,sp+4+n)
   u.mem_write(ovt,pe.get_data(sourcevt-base,0x100));w(ovt+0x20,0x20048000);w(tvt+0x84,0x20048010);w(obj,ovt);w(obj+offset,typ);w(obj+0x21c,house);w(typ,tvt);u.mem_write(typ+0xcce,bytes([naval]));w(fac+0x58,obj);w(fac+0x6c,house);w(fac+0x60,400);w(fac+0x68,1000);w(house+0x30c,10000);w(house+counter,2);w(0xa8ed84,5101);w(0xa8b238,1);w(0xa8e7ac,0);w(ui+0x54,1);w(ui+0x64,fac)
   calls=[];writes=[];phase=['initial'];rng=[]
   def hook(e,pc,size,data):
    if pc==0x20048000:calls.append(dict(phase=phase[0],kind='destructor',object=hex(e.reg_read(UC_X86_REG_ECX))));ret(0,4)
    elif pc==0x20048010:calls.append(dict(phase=phase[0],kind='cost'));ret(1000,4)
    elif pc==0x4068e0:ret(0)
    elif pc==0x4f42f0:ret(0,4)
    elif pc==0x4c9ff0:calls.append(dict(phase=phase[0],kind='abandon',object=hex(r(fac+0x58))))
    elif pc==0x4f9950:calls.append(dict(phase=phase[0],kind='refund',value=r(e.reg_read(UC_X86_REG_ESP)+4)))
    elif pc in (0x65c780,0x65c7e0):rng.append(hex(pc))
   def onwrite(e,access,address,size,value,data):
    if not 0x30000000<=address<0x30010000:writes.append(dict(phase=phase[0],address=hex(address),size=size,value=value))
   u.hook_add(UC_HOOK_CODE,hook);u.hook_add(UC_HOOK_MEM_WRITE,onwrite)
   def run(entry,this,args=()):
    sp=0x30008000;w(sp,stop)
    for i,arg in enumerate(args):w(sp+4+i*4,arg)
    u.reg_write(UC_X86_REG_ESP,sp);u.reg_write(UC_X86_REG_ECX,this);u.emu_start(entry,stop,count=50000);assert u.reg_read(UC_X86_REG_EIP)==stop
   if local:phase[0]='sidebar';run(0x6abb60,ui,(fac,))
   phase[0]='shared';run(0x4c9ff0,fac)
   final=dict(balance=r(house+0x30c),counter=r(house+counter),object=r(fac+0x58),factory=bytes(u.mem_read(fac,0x74)).hex(),house=bytes(u.mem_read(house,0x16140)).hex(),global_guard=r(0xa8e7ac))
   assert final['balance']==10600 and final['counter']==1 and final['object']==0
   assert len([c for c in calls if c['kind']=='refund'])==1 and len([c for c in calls if c['kind']=='destructor'])==1 and not rng
   if local:assert not [v for v in writes if v['phase']=='shared']
   cases.append(dict(kind=kind,local=local,calls=calls,writes=writes,rng_calls=rng,final=final,passed=True))
 for kind in ('unit','naval','infantry'):
  x=[c for c in cases if c['kind']==kind];assert x[0]['final']==x[1]['final']
 for c in cases:
  for field in ('house','factory'):c['final'][field+'_sha256']=hashlib.sha256(bytes.fromhex(c['final'].pop(field))).hexdigest()
 a.output.write_text(json.dumps(dict(binary_sha256=EXPECTED_SHA256,producer_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),cases=cases,limitations=['Full selected sidebar helper and Abandon byte paths executed; cost, destructor, logger and UI redraw are explicit stubs.','Destructor reentrancy/object side effects not tested; second call exact null path has no non-stack writes or dependencies.','RTTI6 tracker path is outside these three classes.','No live multiplayer reproduction or proof of incident cause.']),indent=2),encoding='utf-8');print(json.dumps(dict(passed=len(cases),output=str(a.output))))
if __name__=='__main__':main()
