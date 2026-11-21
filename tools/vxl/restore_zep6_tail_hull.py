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
OUT=ROOT/'extracted_mix'/'基洛夫素材制作';REF=OUT/'reference';backup=OUT/'backup_before_original_tail_hull';backup.mkdir(exist_ok=True)
if not (backup/'zep6.vxl').exists():(backup/'zep6.vxl').write_bytes((OUT/'zep6.vxl').read_bytes())
raw=(backup/'zep6.vxl').read_bytes();before=parse_vxl(raw)
def decode(v):return {(x,y,c['z']):(c['color'],c['normal']) for (x,y),col in v['limbs'][0]['voxels'].items() for c in col}
original=decode(before);model=original.copy();src=decode(parse_vxl((REF/'zep.vxl').read_bytes()))
tree=ast.parse((ROOT/'launcher_lib/utils/render/vxl_render.py').read_text(encoding='utf-8'));normals=np.array(next(ast.literal_eval(n.value) for n in ast.walk(tree) if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='_GAME_NORMALS' for t in n.targets)));nt=cKDTree(normals)
# Tail assembly is the taper surrounded by the four original fins (x=0..18).
# Restore original envelope voxels, while keeping every red fin voxel including
# the most recent thickness additions.
TAIL_END=18
red=lambda value:16<=value[0]<=31
preserved_red={p:v for p,v in original.items() if p[0]<=TAIL_END and red(v)}
removed=0;restored=0
for p,v in list(model.items()):
 if p[0]<=TAIL_END and not red(v):
  if p in src:model[p]=src[p];restored+=1
  else:del model[p];removed+=1
for p,v in src.items():
 if p[0]<=TAIL_END and p not in preserved_red:model[p]=v
model.update(preserved_red)
assert all(model[p]==v for p,v in preserved_red.items())
assert all(model[p]==v for p,v in original.items() if p[0]>TAIL_END)
assert all(model[p]==v for p,v in src.items() if p[0]<=TAIL_END and p not in preserved_red)
summaries={'tail_x_range':[0,TAIL_END],'raised_armor_voxels_removed':removed,'source_voxels_restored':restored,'thickened_red_tail_fins_preserved':len(preserved_red),'rest_of_model_unchanged':True}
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
sheet.save(OUT/'zep6_原版尾部八方向总览.png');comp.save(OUT/'zep6_尾部去装甲对比.png');(OUT/'zep6_original_tail_report.json').write_text(json.dumps({'tail_restoration':summaries,'roundtrip_exact':True},indent=2));print(summaries)


