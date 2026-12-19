"""Test saved-slot restoration with an explicitly synthetic intervening normalizer."""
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
 for start,call,stop in ((0x685b5b,0x685ba1,0x685c0e),(0x6861a6,0x6861ec,0x686272)):
  u=Uc(UC_ARCH_X86,UC_MODE_32);u.mem_map(0x400000,(max(len(im),pe.OPTIONAL_HEADER.SizeOfImage)+4095)&~4095);u.mem_write(0x400000,im);u.mem_map(0x20000000,0x10000)
  def w(addr,val):u.mem_write(addr,struct.pack('<I',val&0xffffffff))
  def r(addr):return struct.unpack('<I',bytes(u.mem_read(addr,4)))[0]
  for j in range(8):w(0xa8b29c+j*4,-2);w(0xa8b2bc+j*4,-2)
  w(0xa8b274,2);u.reg_write(UC_X86_REG_ESP,0x20008000);seen=[]
  def hook(e,addr,size,data):
   if addr==call:
    for j in range(8):w(0xa8b29c+j*4,j);w(0xa8b2bc+j*4,j)
    seen.append({'before_restore_country':r(0xa8b2a4),'before_restore_color':r(0xa8b2c4)})
    e.reg_write(UC_X86_REG_EAX,1);e.reg_write(UC_X86_REG_EIP,addr+size)
  u.hook_add(UC_HOOK_CODE,hook);u.emu_start(start,stop,count=1000)
  assert r(0xa8b2a4)==0xfffffffe and r(0xa8b2c4)==0xfffffffe
  cases.append({'entry':hex(start),'replaced_call':hex(call),'intervening_changes':seen,'after_country':r(0xa8b2a4),'after_color':r(0xa8b2c4),'passed':True})
 with a.output.open('x',encoding='utf8') as f:json.dump({'binary_sha256':sha,'producer_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'cases':cases,'limitations':['The 5DB680 call is replaced with a synthetic writer; no evidence it really invokes normalization.','Actual case48 stack uses 52E745, not either direct save/restore caller.','Demonstrates overwrite mechanics only, not the cause of case48.']},f,indent=2)
 print(json.dumps({'passed':len(cases),'output':str(a.output)}))
if __name__=='__main__':main()
