from pathlib import Path
b=Path('gamemd.exe').read_bytes()
for k in [b'SensorsSight',b'Sensors',b'SensorsSight\0',b'Sensors\0']:
 p=0
 while (p:=b.find(k,p))>=0:
  print(k,hex(p),b[max(0,p-24):p+len(k)+12]); p+=1
