"""Local Capstone evidence for the infantry deploy/weapon virtual paths."""
from pathlib import Path
import struct,json,hashlib
import pefile,capstone
p=Path('gamemd.exe');data=p.read_bytes();pe=pefile.PE(data=data);md=capstone.Cs(capstone.CS_ARCH_X86,capstone.CS_MODE_32)
out=[]
def dump(a,n):
 out.append('REGION '+hex(a))
 for i in md.disasm(pe.get_data(a-0x400000,n),a):out.append('%08x %s %s'%(i.address,i.mnemonic,i.op_str))
for slot in [0x2e4,0x3c0,0x3c8,0x480,0x4dc,0x5f0,0x5f4,0x5f8]:
 a=struct.unpack('<I',pe.get_data(0x7eb058+slot-0x400000,4))[0];out.append('SLOT '+hex(slot)+' -> '+hex(a));dump(a,340 if slot!=0x2e4 else 1500)
dump(0x51b350,650)
dump(0x51aa40,2000)
dump(0x51c8b0,1800)
dump(0x51b1f0,350)
dump(0x51e000,6000)
for a in range(0x510000,0x525000):
 raw=pe.get_data(a-0x400000,7)
 if raw[:2] in (b'\x83\xb9',b'\x8b\x81',b'\x8b\x89',b'\x80\xb9') and raw[2:6] in (struct.pack('<I',0x6c4),struct.pack('<I',0x6e4)):
  dump(a,45)
dest=Path('.temp/infantry-deploy');dest.mkdir(exist_ok=True);(dest/'native.txt').write_text(chr(10).join(out));(dest/'identity.json').write_text(json.dumps(dict(path=str(p.resolve()),sha256=hashlib.sha256(data).hexdigest())))
print(chr(10).join(x for x in out if x.startswith('SLOT')))
