"""Shorten ZEP6 lateral fan mounts and enlarge all four existing fan pods."""
from pathlib import Path
from collections import defaultdict
import sys,struct,json,ast,math
import numpy as np
from scipy.spatial import cKDTree
from PIL import Image,ImageDraw
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from launcher_lib.utils.formats.vxl import parse_vxl
from launcher_lib.utils.formats.hva import parse_hva
from launcher_lib.utils.render.vxl_render import VxlRenderer
OUT=ROOT/'extracted_mix'/'基洛夫素材制作';REF=OUT/'reference';backup=OUT/'backup_before_horn_root_border';backup.mkdir(exist_ok=True)
if not (backup/'zep6.vxl').exists():(backup/'zep6.vxl').write_bytes((OUT/'zep6.vxl').read_bytes())
raw=(backup/'zep6.vxl').read_bytes();before=parse_vxl((OUT/'zep6.vxl').read_bytes())
def decode(v):return {(x,y,c['z']):(c['color'],c['normal']) for (x,y),col in v['limbs'][0]['voxels'].items() for c in col}
original=decode(before);model=original.copy();src=decode(parse_vxl((REF/'zep.vxl').read_bytes()))
tree=ast.parse((ROOT/'launcher_lib/utils/render/vxl_render.py').read_text(encoding='utf-8'));normals=np.array(next(ast.literal_eval(n.value) for n in ast.walk(tree) if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='_GAME_NORMALS' for t in n.targets)));nt=cKDTree(normals)
base=decode(parse_vxl((OUT/'backup_before_rhino_horn'/'zep6.vxl').read_bytes()));rim={}
horn={p for p,v in original.items() if p not in base and 76<=p[0]<=124 and p[2]>=53 and 34<=v[0]<=58}
assert len(horn)>700
ht=cKDTree(np.array(list(horn),float));contact=[]
# Trace the exposed armour immediately outside the horn's actual footprint.
# This follows the intersection with curved plates, not a rectangular decal.
for p,(c,n) in original.items():
 x,y,z=p
 if not (76<=x<=105 and 23<=y<=36 and 49<=z<=59):continue
 if p not in base:continue
 if not ((x,y,z+1) not in original or (x,y-1,z) not in original or (x,y+1,z) not in original):continue
 dist,_=ht.query(p)
 if dist<=1.85:
  rim[p]=(58,n);contact.append(p)
# A one-voxel dark root lip on the horn closes the loop where plates obscure
# the contact. It remains confined to the base, leaving the broad faces intact.
for p in horn:
 x,y,z=p
 if x>105 or z>58:continue
 if not any((x+dx,y+dy,z+dz) in base for dx,dy,dz in ((0,0,-1),(0,-1,0),(0,1,0),(-1,0,0),(1,0,0))):continue
 if not any((x,y+dy,z) not in original for dy in (-1,1)):continue
 rim[p]=(58,original[p][1])
assert len(rim)>30
seed=dict(rim)
# Front rim has a three-voxel band and a one-voxel raised outer lip.
# Expand the root trace across the surface by one voxel, then raise the lip.
for p,(c,n) in seed.items():
 x,y,z=p
 for dx,dy in ((0,0),(-1,0),(1,0),(0,-1),(0,1)):
  xx,yy=x+dx,y+dy
  if not (74<=xx<=105 and 22<=yy<=37):continue
  candidates=[q for q in original if q[0]==xx and q[1]==yy and abs(q[2]-z)<=1 and q in base]
  if candidates:
   q=max(candidates,key=lambda t:t[2]);rim[q]=(57,original[q][1])
for p,(c,n) in list(rim.items()):
 x,y,z=p
 if p in base:
  q=(x,y,z+1)
  if q not in original:rim[q]=(58,n)
# Raise exposed horn root side lips outward one layer, never overpaint faces.
for p,(c,n) in seed.items():
 if p in base:continue
 x,y,z=p;dy=1 if y>29.5 else -1;q=(x,y+dy,z)
 if q not in original:rim[q]=(58,n)
model.update(rim)
assert all(model[p]==v for p,v in original.items() if p not in rim)
summaries={'root_border_voxels':len(rim),'added_lip_voxels':len(set(rim)-set(original)),'band_width_voxels':3,'raised_lip_voxels':1,'palette_indices':[57,58],'matched_front_rim_profile':True}
X,Y,Z=raw[-4:-1];cols=defaultdict(list)
for x,y,z in model:cols[x,y].append(z)
data=bytearray();starts=[];ends=[]
for y in range(Y):
 for x in range(X):
  zs=sorted(cols[x,y])
  if not zs:starts.append(-1);ends.append(-1);continue
  starts.append(len(data));cursor=0;i=0
  while i<len(zs):
   a=zs[i];b=a;i+=1
   while i<len(zs) and zs[i]==b+1:b=zs[i];i+=1
   data+=bytes((a-cursor,b-a+1))
   for z in range(a,b+1):data+=bytes(model[x,y,z])
   data+=bytes((b-a+1,));cursor=b+1
  if cursor<Z:data+=bytes((Z-cursor,0,0))
  ends.append(len(data)-1)
st=struct.pack(f'<{len(starts)}i',*starts);en=struct.pack(f'<{len(ends)}i',*ends);body=st+en+data
result=bytearray(raw[:830]);struct.pack_into('<I',result,28,len(body));result+=body;tail=bytearray(raw[-92:]);struct.pack_into('<III',tail,0,0,len(st),len(st)+len(en));result+=tail
fixed=parse_vxl(result);assert decode(fixed)==model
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
sheet.save(OUT/'zep6_加厚根部包边八方向总览.png');comp.save(OUT/'zep6_根部包边加厚对比.png');(OUT/'zep6_horn_root_border_report.json').write_text(json.dumps({'front_rim':summaries,'roundtrip_exact':True},indent=2));print(summaries)



