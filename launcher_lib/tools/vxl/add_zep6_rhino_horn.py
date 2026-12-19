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
OUT=ROOT/'extracted_mix'/'基洛夫素材制作';REF=OUT/'reference';backup=OUT/'backup_before_rhino_horn';backup.mkdir(exist_ok=True)
if not (backup/'zep6.vxl').exists():(backup/'zep6.vxl').write_bytes((OUT/'zep6.vxl').read_bytes())
raw=(backup/'zep6.vxl').read_bytes();before=parse_vxl(raw)
def decode(v):return {(x,y,c['z']):(c['color'],c['normal']) for (x,y),col in v['limbs'][0]['voxels'].items() for c in col}
original=decode(before);model=original.copy();src=decode(parse_vxl((REF/'zep.vxl').read_bytes()))
tree=ast.parse((ROOT/'launcher_lib/utils/render/vxl_render.py').read_text(encoding='utf-8'));normals=np.array(next(ast.literal_eval(n.value) for n in ast.walk(tree) if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='_GAME_NORMALS' for t in n.targets)));nt=cKDTree(normals)
# A swept, tapering elliptical horn rooted in the foremost upper armour.
# Radius goes continuously to zero; directional normals include the taper.
centers=[];radii=[];horn={};base_normal_count=0
for i in range(121):
 t=i/120.;centers.append((100+18*t+5*t*t,29.5,54+17*t+2*t*t));radii.append((6.4*(1-t)**.92,4.4*(1-t)**.92))
centers=np.array(centers);radii=np.array(radii)
for x in range(93,125):
 for y in range(24,36):
  for z in range(52,75):
   p=(x,y,z)
   if p in model:continue
   best=None
   for i in range(120):
    t=i/120.;c=centers[i];tangent=np.array((18+10*t,0.,17+4*t));tangent/=np.linalg.norm(tangent);side=np.array((0.,1.,0.));up=np.cross(tangent,side)
    d=np.array(p)-c;along=np.dot(d,tangent)
    if abs(along)>.45:continue
    ru,ry=radii[i];u=np.dot(d,up);v=np.dot(d,side);q=(u/ru)**2+(v/ry)**2
    if q>1:continue
    # Surface gradient of the taper gives upward/forward-facing tip normals.
    direction=up*u/(ru*ru)+side*v/(ry*ry)+tangent*(.14+.40*t)
    if np.linalg.norm(direction)<1e-9:direction=tangent
    direction/=np.linalg.norm(direction)
    if best is None or q>best[0]:best=(q,direction,t,u,v)
   if best is None:continue
   q,direction,t,u,v=best;ni=int(nt.query(direction)[1])
   # Dark armoured root and gunmetal shaft, with a restrained steel cutting ridge.
   color=55 if t<.12 else 52 if t<.72 else 50
   if u>0 and abs(v)<1.0:color=49 if t<.75 else 47
   horn[p]=(color,ni)
# Cap the exact tip and preserve all pre-existing armour voxels.
for p in ():
 if p not in model:horn[p]=(47,int(nt.query((.75,0.,.66))[1]))
model.update(horn)
assert len(horn)>300
assert all(model[p]==v for p,v in original.items())
summaries={'horn_added_voxels':len(horn),'root_center':[100,29.5,54],'tip':[123,29.5,73],'normal_indices':len(set(n for c,n in horn.values())),'original_model_preserved':True}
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
sheet.save(OUT/'zep6_犀牛角八方向总览.png');comp.save(OUT/'zep6_犀牛角添加对比.png');(OUT/'zep6_horn_report.json').write_text(json.dumps({'horn':summaries,'roundtrip_exact':True},indent=2));print(summaries)



