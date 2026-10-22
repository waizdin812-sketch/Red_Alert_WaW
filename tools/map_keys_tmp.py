from pathlib import Path
import struct
b=Path('gamemd.exe').read_bytes(); pe=struct.unpack_from('<I',b,0x3c)[0]; n=struct.unpack_from('<H',b,pe+6)[0]; sz=struct.unpack_from('<H',b,pe+20)[0]; st=pe+24+sz; base=struct.unpack_from('<I',b,pe+24+28)[0]
def va(off):
 for i in range(n):
  o=st+i*40; vs,rv,rs,ro=struct.unpack_from('<IIII',b,o+8)
  if ro<=off<ro+rs: return hex(base+rv+off-ro)
for key in [b'SensorsSight\0',b'Sensors\0',b'IsGattling\0']:
 p=0
 while (p:=b.find(key,p))>=0: print(key,hex(p),va(p));p+=1
