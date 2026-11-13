"""Bounded air-tracker removal probe; actual Infantry getter/setter, explicit find stub."""
import hashlib,json,struct
from pathlib import Path
import pefile
from unicorn import Uc,UC_ARCH_X86,UC_MODE_32,UC_HOOK_CODE
from unicorn.x86_const import UC_X86_REG_ECX,UC_X86_REG_ESP,UC_X86_REG_EIP
from export_infantry_pe_evidence import EXPECTED_SHA256

def main():
 out=Path('log/gamemd_flight_tracker_cleanup_probe_20261111.json')
 if out.exists():raise FileExistsError(out)
 raw=Path('gamemd.exe').read_bytes();assert hashlib.sha256(raw).hexdigest()==EXPECTED_SHA256
 pe=pefile.PE(data=raw);image=pe.get_memory_mapped_image();rows=[]
 for count,index in [(1,0),(2,0),(2,1),(0,-1)]:
  u=Uc(UC_ARCH_X86,UC_MODE_32);base=pe.OPTIONAL_HEADER.ImageBase
  u.mem_map(base,(max(len(image),pe.OPTIONAL_HEADER.SizeOfImage)+4095)&~4095);u.mem_write(base,image)
  obj,tracker,vt,find,items,cell=0x20000000,0x20002000,0x20006000,0x20007000,0x20008000,0x20009000
  u.mem_map(obj,0x10000);u.mem_map(0x30000000,0x10000)
  def w(a,v):u.mem_write(a,struct.pack('<I',v&0xffffffff))
  def r(a):return struct.unpack('<I',bytes(u.mem_read(a,4)))[0]
  w(obj,0x7EB058);w(obj+0x560,50|(50<<16));w(obj+0x55c,49|(50<<16))
  w(0x87f914,400);w(0x87f918,400)
  bucket=tracker+(2+2*20)*24
  w(bucket,vt);w(vt+0x10,find);w(bucket+4,items);w(bucket+0x10,count)
  initial=[obj if n==index else 0x22220000+n for n in range(count)]
  for n,v in enumerate(initial):w(items+4*n,v)
  u.mem_write(find,b'\xb8'+struct.pack('<I',index&0xffffffff)+b'\xc2\x04\x00')
  u.mem_write(cell+0x7c,struct.pack('<24H',*([3]*24)))
  before=bytes(u.mem_read(cell,0x100));sp=0x30008000;stop=0x3000f000
  w(sp,stop);w(sp+4,obj);u.reg_write(UC_X86_REG_ECX,tracker);u.reg_write(UC_X86_REG_ESP,sp)
  trace=[];u.hook_add(UC_HOOK_CODE,lambda engine,a,s,d:trace.append(hex(a)))
  u.emu_start(0x4135d0,stop,count=2000,timeout=1000000)
  expected=initial[:];
  if 0<=index<count:expected.pop(index)
  actual=[r(items+4*n) for n in range(r(bucket+0x10))]
  assert actual==expected and bytes(u.mem_read(cell,0x100))==before
  assert r(obj+0x560)==r(0x887850) and r(obj+0x55c)==49|(50<<16)
  assert u.reg_read(UC_X86_REG_EIP)==stop and u.reg_read(UC_X86_REG_ESP)==sp+8
  rows.append(dict(count=count,find_index=index,remaining=actual,passed=True,trace=trace))
 with out.open('x',encoding='utf-8') as f:json.dump(dict(binary_sha256=EXPECTED_SHA256,cases=rows,limitations=['Artificial bucket/object and standalone sensor canary; no complete map or live game.','Container Find virtual method is an explicit index-returning stub; getter/setter and vector compaction execute original bytes.','No sensor callback is called along tested paths. This does not exclude cleanup elsewhere in object lifecycle.']),f,indent=2)
 print(json.dumps(dict(output=str(out),passed=len(rows))))
if __name__=='__main__':main()
