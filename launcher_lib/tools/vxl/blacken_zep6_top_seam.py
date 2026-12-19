"""Blacken ZEP6 dorsal armour seam and armour/fin root contact."""
from pathlib import Path
from collections import defaultdict
import sys,struct,json,hashlib
from PIL import Image,ImageDraw
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from launcher_lib.utils.formats.vxl import parse_vxl
from launcher_lib.utils.formats.hva import parse_hva
from launcher_lib.utils.render.vxl_render import VxlRenderer
OUT=ROOT/'extracted_mix'/'基洛夫素材制作';REF=OUT/'reference';backup=OUT/'backup_before_black_top_seam';backup.mkdir(exist_ok=True)
if not (backup/'zep6.vxl').exists():(backup/'zep6.vxl').write_bytes((OUT/'zep6.vxl').read_bytes())
raw=(backup/'zep6.vxl').read_bytes();before=parse_vxl(raw)
def decode(v):return {(x,y,c['z']):(c['color'],c['normal']) for (x,y),col in v['limbs'][0]['voxels'].items() for c in col}
model=decode(before);v3=decode(parse_vxl((OUT/'zep3.vxl').read_bytes()));src=decode(parse_vxl((REF/'zep.vxl').read_bytes()))
armor={p for p,v in v3.items() if v[0] in (55,59,72,73,74,75,76) and (p not in src or v!=src[p]) and p[0]<=104 and p[2]>39 and p in model}
top={}
for x,y,z in armor:top[x,y]=max(top.get((x,y),0),z)
fin={p for p,(c,n) in model.items() if 16<=c<=31 and 29<=p[0]<=62 and 26<=p[1]<=33 and p[2]>=51}
# Centreline is a crisp narrow black seam. Beside the fin it follows the
# actual armour/red-fin contact instead of painting a stripe onto the red fin.
targets=set()
for p in armor:
 x,y,z=p
 if z<top[x,y]-1:continue
 if 28<=y<=31:targets.add(p);continue
 if 24<=y<=35 and any((x,y+dy,z+dz) in fin for dy in (-1,0,1) for dz in (0,1)):
  targets.add(p)
result=bytearray(raw);ss,se,sd=struct.unpack_from('<III',raw,len(raw)-92);X,Y,Z=raw[-4:-1]
for j in range(X*Y):
 start=struct.unpack_from('<i',raw,830+ss+j*4)[0];end=struct.unpack_from('<i',raw,830+se+j*4)[0]
 if start<0:continue
 pos=830+sd+start;stop=830+sd+end;z=0
 while pos<=stop:
  skip,count=raw[pos:pos+2];pos+=2;z+=skip
  for _ in range(count):
   if (j%X,j//X,z) in targets:result[pos]=63
   pos+=2;z+=1
  pos+=1
fixed=parse_vxl(result);after=decode(fixed)
assert after.keys()==model.keys() and all(after[p][1]==v[1] for p,v in model.items())
assert all(after[p]==v for p,v in model.items() if p not in targets)
assert all(after[p][0]==63 for p in targets)
(OUT/'zep6.vxl').write_bytes(result);hva=parse_hva((OUT/'zep6.hva').read_bytes());rd=OUT/'zep6_八方向渲染'
sheet=Image.new('RGB',(1920,880),'#20252b');draw=ImageDraw.Draw(sheet);comp=sheet.copy();cd=ImageDraw.Draw(comp)
for i,angle in enumerate(range(0,360,45)):
 im=VxlRenderer.render_vxl(fixed,hva_result=hva,rotation_deg=angle,remap_color='red',pal_path=str(REF/'unittem.pal'),vpl_path=str(REF/'voxels.vpl'),canvas_size=384,crop=False)
 bb=im.getchannel('A').getbbox();assert bb and bb[0]>0 and bb[1]>0 and bb[2]<384 and bb[3]<384
 im.save(rd/f'zep6_{angle:03d}.png');pic=im.crop(bb);pic=pic.resize((pic.width*3,pic.height*3),Image.Resampling.NEAREST);col=i%4;row=i//4
 sheet.paste(pic,(col*480+(480-pic.width)//2,row*440+(410-pic.height)//2),pic);draw.text((col*480+12,row*440+416),f'ZEP6 {angle:03d} deg',fill='white')
 if angle in (0,45,225,270):
  col=(0,45,225,270).index(angle)
  for row,version in enumerate((before,fixed)):
   pic=VxlRenderer.render_vxl(version,hva_result=hva,rotation_deg=angle,remap_color='red',pal_path=str(REF/'unittem.pal'),vpl_path=str(REF/'voxels.vpl'));pic=pic.resize((pic.width*3,pic.height*3),Image.Resampling.NEAREST);comp.paste(pic,(col*480+(480-pic.width)//2,row*440+(410-pic.height)//2),pic);cd.text((col*480+12,row*440+416),f'{"BEFORE" if row==0 else "AFTER"} {angle:03d} deg',fill='white')
 print('rendered',angle,flush=True)
sheet.save(OUT/'zep6_顶部黑缝八方向总览.png');comp.save(OUT/'zep6_顶部接缝改黑对比.png')
report={'black_seam_voxels':len(targets),'changed_colors':sum(after[p]!=v for p,v in model.items()),'normal_geometry_fin_unchanged':True,'palette_index':63,'sha256':hashlib.sha256(result).hexdigest()}
(OUT/'zep6_top_seam_report.json').write_text(json.dumps(report,indent=2));print(report)
