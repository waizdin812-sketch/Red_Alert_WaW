"""Compare original CALL and installed payload using native missing INI lookup."""
import argparse,hashlib,json,struct,sys
from pathlib import Path
import pefile
from unicorn import Uc,UC_ARCH_X86,UC_MODE_32,UC_HOOK_CODE,UC_HOOK_MEM_WRITE
from unicorn.x86_const import *
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from export_infantry_pe_evidence import EXPECTED_SHA256

def main():
 p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path);a=p.parse_args()
 if a.output.exists():p.error('Refusing overwrite')
 raw=Path('gamemd.exe').read_bytes();sha=hashlib.sha256(raw).hexdigest();assert sha==EXPECTED_SHA256
 pe=pefile.PE(data=raw);image=pe.get_memory_mapped_image();base=pe.OPTIONAL_HEADER.ImageBase;size=(max(len(image),pe.OPTIONAL_HEADER.SizeOfImage)+4095)&~4095
 regs={'eax':UC_X86_REG_EAX,'ebx':UC_X86_REG_EBX,'ecx':UC_X86_REG_ECX,'edx':UC_X86_REG_EDX,'esi':UC_X86_REG_ESI,'edi':UC_X86_REG_EDI,'ebp':UC_X86_REG_EBP,'esp':UC_X86_REG_ESP,'eflags':UC_X86_REG_EFLAGS}
 cases=[]
 for scenario in ('cached_section_missing_key','empty_ini_missing_section','nonempty_sorted_section_missing_key','nonempty_unsorted_section_missing_key'):
  runs=[]
  for patched in (False,True):
   u=Uc(UC_ARCH_X86,UC_MODE_32);u.mem_map(base,size);u.mem_write(base,image);u.mem_map(0x20000000,0x20000);u.mem_map(0x30000000,0x10000)
   if not patched:u.mem_write(0x4fb64b,bytes.fromhex('e850ebfcff'))
   obj,typ,ini,factory,vt,api=0x20001000,0x20003000,0x20007000,0x2000b000,0x2000d000,0x2001f000
   def w(addr,val):u.mem_write(addr,struct.pack('<I',val&0xffffffff))
   w(obj,vt);w(vt+0x84,api);w(obj+0x21c,0x20005000);u.mem_write(typ+0x24,b'TRANSPORT\0');w(0x887048,ini);w(ini,0x7e1af4)
   if scenario!='empty_ini_missing_section':w(ini+4,typ+0x24);w(ini+8,0x20008000)
   else:w(ini+4,0x20006000);w(ini+8,0x20008000)
   if scenario.startswith('nonempty_'):
    w(0x2000802c,0x20009000);w(0x20008030,2);w(0x20008034,2);w(0x20008038,int('unsorted' not in scenario));w(0x20009000,2 if 'unsorted' in scenario else 1);w(0x20009008,1 if 'unsorted' in scenario else 2)
   w(factory+0x58,obj);w(factory+0x24,0x36);w(0xa8ed84,100)
   for k,v in {'eax':0x11111111,'ebx':factory,'ecx':factory,'edx':0x22222222,'esi':obj,'edi':0x33333333,'ebp':0x44444444,'esp':0x30008000,'eflags':0x202}.items():u.reg_write(regs[k],v)
   writes=[];calls=[];rng=[]
   def write(engine,access,addr,n,value,data):
    if not 0x30000000<=addr<0x30010000:writes.append({'address':hex(addr),'size':n,'value':hex(value&((1<<(8*n))-1))})
   def hook(engine,addr,n,data):
    if addr in (0x4ca1a0,0x528a10):calls.append(hex(addr))
    if addr in (0x65c780,0x65c7e0):rng.append(hex(addr))
    if addr==api:
     esp=engine.reg_read(UC_X86_REG_ESP);ret=struct.unpack('<I',bytes(engine.mem_read(esp,4)))[0];engine.reg_write(UC_X86_REG_EAX,typ);engine.reg_write(UC_X86_REG_EIP,ret);engine.reg_write(UC_X86_REG_ESP,esp+4)
   u.hook_add(UC_HOOK_MEM_WRITE,write);u.hook_add(UC_HOOK_CODE,hook);u.emu_start(0x4fb64b,0x4fb650,count=100000)
   assert u.reg_read(UC_X86_REG_EIP)==0x4fb650
   runs.append({'patched':patched,'registers':{k:hex(u.reg_read(v)) for k,v in regs.items()},'writes_outside_stack':writes,'calls':calls,'rng_entries':rng,'factory':bytes(u.mem_read(factory,0x80)).hex(),'object':bytes(u.mem_read(obj,0x800)).hex()})
  differences={k:[runs[0][k],runs[1][k]] for k in ('registers','factory','object') if runs[0][k]!=runs[1][k]}
  assert not differences and not any(x['rng_entries'] for x in runs)
  cases.append({'scenario':scenario,'runs':runs,'register_factory_object_differences':differences,'passed':True})
 out={'binary_sha256':sha,'producer_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'cases':cases,'limitations':['Type virtual getter alone is stubbed; actual installed payload, CompletedProduction, ReadString and reached callees execute.','Synthetic INI shapes cover empty/nonempty, sorted/unsorted cached sections and nonexistent section, not every real dictionary shape.','Original hook restored only in emulator memory; disk EXE untouched.','Stack scratch below live ESP differs by design; live registers including EFLAGS and Factory/transport bytes compared.','RNG entry watch covers 65C780/65C7E0; outside-stack writes are retained for independent review.']}
 with a.output.open('x',encoding='utf-8') as f:json.dump(out,f,indent=2)
 print(json.dumps({'passed':len(cases),'summary':[(c['scenario'],[r['writes_outside_stack'] for r in c['runs']]) for c in cases]}))
if __name__=='__main__':main()
