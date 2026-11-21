from pathlib import Path
import sys,struct,json
sys.path.insert(0,str(Path.cwd()))
from launcher_lib.utils.formats.vxl import parse_vxl
p=Path('extracted_mix/北欧三坦克法线重置')
for stem in ('aawt','apwt','wt'):
 old=(p/'original_backup'/(stem+'.vxl')).read_bytes();new=(p/(stem+'.vxl')).read_bytes();v=parse_vxl(old);allowed=set();bodyoff=802+28*len(v['limbs'])
 for li,l in enumerate(v['limbs']):
  ss,se,sd=struct.unpack_from('<III',old,len(old)-92*len(v['limbs'])+92*li)
  for j in range(l['x_size']*l['y_size']):
   start=struct.unpack_from('<i',old,bodyoff+ss+j*4)[0];end=struct.unpack_from('<i',old,bodyoff+se+j*4)[0]
   if start<0:continue
   pos=bodyoff+sd+start;stop=bodyoff+sd+end
   while pos<=stop:
    count=old[pos+1];pos+=2
    for _ in range(count):allowed.add(pos+1);pos+=2
    pos+=1
 diff={i for i,(a,b) in enumerate(zip(old,new)) if a!=b};assert len(old)==len(new) and diff<=allowed
 assert all(new[i]<256 for i in allowed)
 assert len(list((p/(stem+'_八方向')).glob('*.png')))==16
 print(stem,'normal-only byte verification passed;',len(diff),'changes; 8 before + 8 after PNGs')
print('All HVA files unchanged:',all((p/(s+'.hva')).read_bytes()==(p/'original_backup'/(s+'.hva')).read_bytes() for s in ('aawt','apwt','wt')))

