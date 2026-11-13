"""Recover case48 saved caller registers and replay caller/constructor with explicit stubs."""
import argparse, hashlib, json, re, struct, zipfile
from pathlib import Path
import capstone, pefile
from unicorn import Uc,UcError,UC_ARCH_X86,UC_MODE_32,UC_HOOK_CODE,UC_HOOK_MEM_INVALID
from unicorn.x86_const import *
from export_infantry_pe_evidence import EXPECTED_SHA256

def main():
 p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);a=p.parse_args()
 if a.output.exists():p.error('Refusing overwrite')
 raw=Path('gamemd.exe').read_bytes();digest=hashlib.sha256(raw).hexdigest();assert digest==EXPECTED_SHA256
 with zipfile.ZipFile('docs/RE/1111/except48.zip') as z: report=z.read('except.txt')
 txt=report.decode('latin1');stack={int(x,16):int(y,16) for x,y in re.findall(r'^([0-9A-F]{8}): ([0-9A-F]{8})',txt,re.M)}
 esp=int(re.search(r'Esp:([0-9A-F]{8})',txt)[1],16)
 recovered={'fault_esp':hex(esp),'saved_edi':hex(stack[esp]),'saved_esi':hex(stack[esp+4]),'saved_ebp':hex(stack[esp+8]),'saved_ebx':hex(stack[esp+12]),'constructor_return':hex(stack[esp+0x44]),'constructor_argument':hex(stack[esp+0x48])}
 assert stack[esp]==0xfffffffe and stack[esp+12]==0xa8b2a4 and stack[esp+0x44]==0x6881a5 and stack[esp+0x48]==0x21
 cleanup=json.loads(Path('log/re_case48_origin_stack_cleanup_20261111.json').read_text())
 for extra in ('extra','extension','final'):cleanup['walks']+=json.loads(Path('log/re_case48_origin_'+extra+'_cleanup_20261111.json').read_text())['walks']
 pops={}
 for walk in cleanup['walks']:
  vals={int(i['operands'],0) if i['operands'] else 0 for i in walk['instructions'] if i['mnemonic']=='ret'}
  if len(vals)==1:pops[int(walk['entry'],16)]=vals.pop()
 pe=pefile.PE(data=raw);base=pe.OPTIONAL_HEADER.ImageBase;im=pe.get_memory_mapped_image()
 u=Uc(UC_ARCH_X86,UC_MODE_32);u.mem_map(base,(max(len(im),pe.OPTIONAL_HEADER.SizeOfImage)+4095)&~4095);u.mem_write(base,im)
 u.mem_map(0x190000,0x20000);u.mem_map(0x20000000,0x40000)
 def w(addr,n):u.mem_write(addr,struct.pack('<I',n&0xffffffff))
 def r(addr):return struct.unpack('<I',bytes(u.mem_read(addr,4)))[0]
 array=0x20030000;obj=0x20000000;slot=stack[esp+12]
 w(slot,stack[esp]);w(slot+0x20,stack[esp+4]);w(0xa83c9c,array);w(array-8,stack[esp+0x48]);w(0xa8b230,0x20020000);w(0x8871e0,0x20020000)
 u.reg_write(UC_X86_REG_ESP,esp+0x4c);u.reg_write(UC_X86_REG_EBX,slot);u.reg_write(UC_X86_REG_EAX,0);u.reg_write(UC_X86_REG_EBP,stack[esp+8])
 md=capstone.Cs(capstone.CS_ARCH_X86,capstone.CS_MODE_32);calls=[];invalid=[];steps=[]
 def hook(e,addr,size,data):
  steps.append(addr)
  ins=next(md.disasm(bytes(e.mem_read(addr,size)),addr))
  if ins.mnemonic=='call' and addr!=0x6881a0:
   target=int(ins.op_str,16) if ins.op_str.startswith('0x') else None
   if target is None:raise RuntimeError('Unexpected indirect call '+hex(addr))
   n=pops.get(target,0);calls.append({'site':hex(addr),'target':hex(target),'stack_cleanup':n,'cleanup_verified':target in pops,'effects':'stubbed'})
   if target==0x7c8e17:e.reg_write(UC_X86_REG_EAX,obj)
   e.reg_write(UC_X86_REG_ESP,e.reg_read(UC_X86_REG_ESP)+n);e.reg_write(UC_X86_REG_EIP,addr+size)
 def bad(e,access,address,size,value,data):invalid.append({'eip':hex(e.reg_read(UC_X86_REG_EIP)),'address':hex(address),'size':size});return False
 u.hook_add(UC_HOOK_CODE,hook);u.hook_add(UC_HOOK_MEM_INVALID,bad)
 try:u.emu_start(0x688167,0x4f5e66,count=20000)
 except UcError as ex:error=str(ex)
 else:error=None
 result={'eip':hex(u.reg_read(UC_X86_REG_EIP)),'esp':hex(u.reg_read(UC_X86_REG_ESP)),'field34':hex(r(obj+0x34)),'invalid':invalid,'error':error,'steps':len(steps)}
 if result['esp']!=hex(esp):print(json.dumps(calls))
 assert result['eip']=='0x4f5e5a' and result['esp']==hex(esp) and result['field34']=='0x21' and invalid[0]['address']=='0xe1',result
 assert r(esp)==stack[esp] and r(esp+12)==slot and r(esp+0x44)==0x6881a5 and r(esp+0x48)==0x21
 out={'binary_sha256':digest,'exception_sha256':hashlib.sha256(report).hexdigest(),'producer_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'recovered':recovered,'slot_index':(slot-0xa8b29c)//4,'replay':result,'stubbed_calls':calls,'limitations':['Saved-register interpretation assumes normal stack discipline and no overwrite of saved values.','Replay uses actual logged saved registers and argument but synthetic heap; array[-2]=0x21 is inferred from caller, not directly dumped memory.','Nested constructor callees are stubbed; full game, preceding normalization and network have not been reproduced.','Zero-cleanup calls without cleanup_verified rely on observed caller convention and need further checking.']}
 with a.output.open('x',encoding='utf8') as f:json.dump(out,f,indent=2)
 print(json.dumps({'recovered':recovered,'slot_index':out['slot_index'],'replay':result,'stubbed_calls':len(calls)}))
if __name__=='__main__':main()
