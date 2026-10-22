from pathlib import Path
import struct
b=Path('gamemd.exe').read_bytes(); pe=struct.unpack_from('<I',b,60)[0]; n=struct.unpack_from('<H',b,pe+6)[0]; sz=struct.unpack_from('<H',b,pe+20)[0]; st=pe+24+sz;base=struct.unpack_from('<I',b,pe+24+28)[0]; secs=[]
for i in range(n):
 o=st+i*40; vs,rv,rs,ro=struct.unpack_from('<IIII',b,o+8);secs.append((rv,rs,ro))
def va(x):
 for rv,rs,ro in secs:
  if ro<=x<ro+rs:return base+rv+x-ro
for k in [b'Shield',b'ForceShield',b'Ammo',b'Reload',b'EmptyReload',b'ManualReload']:
 p=0
 while 1:
  p=b.find(k+b'\0',p)
  if p<0:break
  print(k.decode(),hex(p),hex(va(p) or 0));p+=1
