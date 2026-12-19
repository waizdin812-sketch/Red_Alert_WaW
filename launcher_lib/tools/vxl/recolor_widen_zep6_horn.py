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
OUT=ROOT/'extracted_mix'/'基洛夫素材制作';REF=OUT/'reference';backup=OUT/'backup_before_armored_wider_horn';backup.mkdir(exist_ok=True)
if not (backup/'zep6.vxl').exists():(backup/'zep6.vxl').write_bytes((OUT/'zep6.vxl').read_bytes())
raw=(backup/'zep6.vxl').read_bytes();before=parse_vxl(raw)
def decode(v):return {(x,y,c['z']):(c['color'],c['normal']) for (x,y),col in v['limbs'][0]['voxels'].items() for c in col}
original=decode(before);model=original.copy();src=decode(parse_vxl((REF/'zep.vxl').read_bytes()))
tree=ast.parse((ROOT/'launcher_lib/utils/render/vxl_render.py').read_text(encoding='utf-8'));normals=np.array(next(ast.literal_eval(n.value) for n in ast.walk(tree) if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='_GAME_NORMALS' for t in n.targets)));nt=cKDTree(normals)
# Isolate the existing horn against the saved pre-horn model.
base=decode(parse_vxl((OUT/'backup_before_rhino_horn'/'zep6.vxl').read_bytes()))
oldhorn={p:v for p,v in original.items() if p not in base}
assert len(oldhorn)>300
model=base.copy();coords=np.array(list(oldhorn),float);values=list(oldhorn.values());kdt=cKDTree(coords)
# Elongate the side silhouette 20% along the hull axis, keeping height/beam.
scale=np.array((1.20,1.,1.));anchor=np.array((100.,29.5,54.));mapped=(coords-anchor)*scale+anchor
lo=np.floor(mapped.min(0)).astype(int);hi=np.ceil(mapped.max(0)).astype(int);horn={}
# Sample the foremost armour material ramp, excluding black seams/rivets.
armcolors=[v[0] for p,v in base.items() if 94<=p[0]<=104 and p[2]>=49 and 72<=v[0]<=79]
from collections import Counter
main=Counter(armcolors).most_common(1)[0][0]
for x in range(lo[0],hi[0]+1):
 for y in range(lo[1],hi[1]+1):
  for z in range(lo[2],hi[2]+1):
   p=(x,y,z)
   if p in model:continue
   q=(np.array(p)-anchor)/scale+anchor;d,i=kdt.query(q)
   if d>.64:continue
   oldcolor,n=values[i];direction=normals[n]/scale;direction/=np.linalg.norm(direction);ni=int(nt.query(direction)[1])
   # Material is armour olive throughout; light/dark sides come from normals.
   horn[p]=(main,ni)
model.update(horn)
assert all(model[p]==v for p,v in base.items())
summaries={'horn_voxels':len(horn),'side_length_scale':1.2,'armour_palette_index':main,'height_and_beam_unchanged':True,'rest_of_model_preserved':True}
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
sheet.save(OUT/'zep6_装甲色宽角八方向总览.png');comp.save(OUT/'zep6_犀牛角改色拉长对比.png');(OUT/'zep6_horn_report.json').write_text(json.dumps({'horn':summaries,'roundtrip_exact':True},indent=2));print(summaries)



