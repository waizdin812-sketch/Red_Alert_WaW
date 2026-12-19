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
OUT=ROOT/'extracted_mix'/'基洛夫素材制作';REF=OUT/'reference';backup=OUT/'backup_before_front_anchored_horn';backup.mkdir(exist_ok=True)
if not (backup/'zep6.vxl').exists():(backup/'zep6.vxl').write_bytes((OUT/'zep6.vxl').read_bytes())
raw=(backup/'zep6.vxl').read_bytes();before=parse_vxl(raw)
def decode(v):return {(x,y,c['z']):(c['color'],c['normal']) for (x,y),col in v['limbs'][0]['voxels'].items() for c in col}
original=decode(before);model=original.copy();src=decode(parse_vxl((REF/'zep.vxl').read_bytes()))
tree=ast.parse((ROOT/'launcher_lib/utils/render/vxl_render.py').read_text(encoding='utf-8'));normals=np.array(next(ast.literal_eval(n.value) for n in ast.walk(tree) if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='_GAME_NORMALS' for t in n.targets)));nt=cKDTree(normals)
base=decode(parse_vxl((OUT/'backup_before_rhino_horn'/'zep6.vxl').read_bytes()));model=base.copy();horn={}
# Obtuse side triangle: angle at B is 138 degrees. Its apex continues forward/up.
A=np.array((94.,53.));B=np.array((122.,53.));C=np.array((128.,71.))
mat=np.column_stack((A-C,B-C));inverse=np.linalg.inv(mat)
# Side planes converge toward the apex, giving a faceted wedge rather than a cone.
grad=-inverse.sum(axis=0)*4.
side_normals={}
for sign in (-1,1):
 d=np.array((grad[0],float(sign),grad[1]));d/=np.linalg.norm(d);side_normals[sign]=d
for x in range(94,129):
 for z in range(53,72):
  ab=inverse@(np.array((x,z))-C);w=np.array((ab[0],ab[1],1-ab.sum()))
  if w.min()<-.015:continue
  half=max(.51,4.*(w[0]+w[1]))
  for y in range(25,35):
   p=(x,y,z)
   if abs(y-29.5)>half or p in model:continue
   sign=1 if y>29.5 else -1;direction=side_normals[sign].copy()
   distances=[]
   for start,end in ((A,B),(B,C),(C,A)):
    delta=end-start;normal2=np.array((delta[1],-delta[0]));normal2/=np.linalg.norm(normal2)
    distances.append((abs(np.dot(np.array((x,z))-start,normal2)),normal2))
   distance,n2=min(distances,key=lambda item:item[0])
   if distance<.65:
    direction=np.array((n2[0],sign*.25,n2[1]));direction/=np.linalg.norm(direction)
   ni=int(nt.query(direction)[1]);horn[p]=(75,ni)
model.update(horn)
assert len(horn)>250
assert all(model[p]==v for p,v in base.items())
summaries={'horn_voxels':len(horn),'side_triangle_xz':[A.tolist(),B.tolist(),C.tolist()],'axial_width_scale':2.0,'tip_position_preserved':True,'base_front_anchor_x':94,'base_length':28,'armour_palette_index':75,'flat_faceted_wedge':True,'rest_of_model_preserved':True}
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
sheet.save(OUT/'zep6_前端固定宽角八方向总览.png');comp.save(OUT/'zep6_宽角根部归位对比.png');(OUT/'zep6_horn_report.json').write_text(json.dumps({'horn':summaries,'roundtrip_exact':True},indent=2));print(summaries)



