"""Check actual shipped cancel-enqueue branch at the capacity boundary."""
from pathlib import Path
import struct,json,pefile
from unicorn import Uc,UC_ARCH_X86,UC_MODE_32,UC_HOOK_CODE
from unicorn.x86_const import UC_X86_REG_EIP
root=Path(__file__).resolve().parents[4]
p=pefile.PE(str(root/'gamemd.exe'));im=p.get_memory_mapped_image();results=[]
for count in [0,127,128,129]:
 u=Uc(UC_ARCH_X86,UC_MODE_32);u.mem_map(0x400000,(len(im)+4095)//4096*4096);u.mem_write(0x400000,im)
 u.mem_write(0xa802c8,struct.pack('<I',count))
 def stop(uc,a,size,data):
  if a in (0x6ab242,0x6ab28f):uc.emu_stop()
 u.hook_add(UC_HOOK_CODE,stop);u.emu_start(0x6ab204,0,count=8)
 dest=u.reg_read(UC_X86_REG_EIP);assert dest==(0x6ab242 if count<128 else 0x6ab28f)
 results.append({'pending_commands':count,'enqueue_path':count<128,'destination':hex(dest)})
print(json.dumps(results,indent=2))
(Path(__file__).parent/'cancel_queue_result.json').write_text(json.dumps(results,indent=2),encoding='utf-8')
