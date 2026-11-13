"""Check post-tokenization country/colour assignment and AI-count handling."""
import argparse,hashlib,json,struct
from pathlib import Path
import pefile
from unicorn import Uc,UC_ARCH_X86,UC_MODE_32,UC_HOOK_CODE
from unicorn.x86_const import *
from export_infantry_pe_evidence import EXPECTED_SHA256
def main():
 p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);a=p.parse_args()
 if a.output.exists():p.error('Refusing overwrite')
 raw=Path('gamemd.exe').read_bytes();sha=hashlib.sha256(raw).hexdigest();assert sha==EXPECTED_SHA256
 pe=pefile.PE(data=raw);im=pe.get_memory_mapped_image();cases=[]
 for country in (-1,-2,0,99):
  u=Uc(UC_ARCH_X86,UC_MODE_32);u.mem_map(0x400000,(max(len(im),pe.OPTIONAL_HEADER.SizeOfImage)+4095)&~4095);u.mem_write(0x400000,im);u.mem_map(0x20000000,0x10000)
  def w(addr,val):u.mem_write(addr,struct.pack('<I',val&0xffffffff))
  def r(addr):return struct.unpack('<I',bytes(u.mem_read(addr,4)))[0]
  u.reg_write(UC_X86_REG_ESP,0x20008000)
  tokens=iter([v for j in range(8) for v in (1,country if j==2 else -1,-2,-2,3)]);active=[None];token_calls=[]
  def hook(e,addr,size,data):
   if addr in (0x5e5bad,0x5e5bcd,0x5e5be8,0x5e5c0f,0x5e5c2b):
    active[0]=next(tokens);e.reg_write(UC_X86_REG_EAX,0x20001000);e.reg_write(UC_X86_REG_EIP,addr+size)
   elif addr in (0x5e5bbe,0x5e5bda,0x5e5bf5,0x5e5c1c,0x5e5c38):
    e.reg_write(UC_X86_REG_EAX,active[0]&0xffffffff);token_calls.append(active[0]);e.reg_write(UC_X86_REG_EIP,addr+size)
  u.hook_add(UC_HOOK_CODE,hook);u.emu_start(0x5e5b9f,0x5e5c58,count=2000)
  count=r(0xa8b274);assert count==(0 if country==-1 else 1);assert r(0xa8b2a4)==country&0xffffffff;assert r(0xa8b2c4)==0xfffffffe
  cases.append({'third_country':country,'third_colour':-2,'ai_count':count,'passed':True})
 with a.output.open('x',encoding='utf8') as f:json.dump({'binary_sha256':sha,'producer_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'cases':cases,'limitations':['Tokenization and integer conversion are stubbed with declared integers.','Tests actual assignment and count logic only; packet legitimacy, sender, ordering and prior normalization not reproduced.','Synthetic eight-slot packet is not recorded traffic from case48.']},f,indent=2)
 print(json.dumps({'passed':len(cases),'output':str(a.output)}))
if __name__=='__main__':main()
