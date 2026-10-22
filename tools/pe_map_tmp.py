from pathlib import Path
import struct
b=Path('gamemd.exe').read_bytes(); pe=struct.unpack_from('<I',b,0x3c)[0]; n=struct.unpack_from('<H',b,pe+6)[0]; sz=struct.unpack_from('<H',b,pe+20)[0]; st=pe+24+sz; base=struct.unpack_from('<I',b,pe+24+28)[0]
for i in range(n):
 o=st+i*40; name=b[o:o+8].split(b'\0')[0]; vs,va,rs,ro=struct.unpack_from('<IIII',b,o+8); print(name,hex(va),hex(rs),hex(ro),hex(base+va-ro))
