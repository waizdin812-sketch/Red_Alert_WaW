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
OUT=ROOT/'extracted_mix'/'基洛夫素材制作';REF=OUT/'reference';backup=OUT/'backup_before_symmetric_fans';backup.mkdir(exist_ok=True)
if not (backup/'zep6.vxl').exists():(backup/'zep6.vxl').write_bytes((OUT/'zep6.vxl').read_bytes())
raw=(backup/'zep6.vxl').read_bytes();before=parse_vxl(raw)
def decode(v):return {(x,y,c['z']):(c['color'],c['normal']) for (x,y),col in v['limbs'][0]['voxels'].items() for c in col}
original=decode(before);model=original.copy();src=decode(parse_vxl((REF/'zep.vxl').read_bytes()))
tree=ast.parse((ROOT/'launcher_lib/utils/render/vxl_render.py').read_text(encoding='utf-8'));normals=np.array(next(ast.literal_eval(n.value) for n in ast.walk(tree) if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='_GAME_NORMALS' for t in n.targets)));nt=cKDTree(normals)
removed=set();summaries=[]
# Clear both complete pod/strut envelopes, including old raised armour slivers
# that reached out beyond the hull and survived the previous material mask.
for p in list(model):
 x,y,z=p
 if min(y,59-y)<=11 and any(abs(x-cx)<=9 and abs(z-cz)<=8 for cx,cz in ((44,38.5),(73,39))):
  del model[p];removed.add(p)
for cx,cz in ((44,38.5),(73,39)):
 sample={p:v for p,v in src.items() if abs(p[0]-cx)<=6 and abs(p[2]-cz)<=6 and p[1]<=5}
 coords=np.array(list(sample),float);values=list(sample.values());stree=cKDTree(coords)
 left={}
 for x in range(cx-7,cx+8):
  for z in range(int(cz)-7,int(cz)+8):
   dx=x-cx;dz=z-cz;r=math.hypot(dx,dz)
   if r>6.6:continue
   for y in range(3,10):
    # Rounded outer rim but a consistent cylindrical barrel, not a scaled blob.
    if y in (3,9) and r>6.1:continue
    q=np.array((cx+dx/1.35,(y-3)/1.12,cz+dz/1.35));_,i=stree.query(q);color=values[i][0]
    if y==3 and r<4.8:
     direction=np.array((0.,-1.,0.))
    elif y==9 and r<4.8:
     direction=np.array((0.,1.,0.))
    else:
     direction=np.array((dx,(-2.5 if y==3 else 2.5 if y==9 else 0.),dz))
    if np.linalg.norm(direction)==0:direction=np.array((0.,-1.,0.))
    direction/=np.linalg.norm(direction);ni=int(nt.query(direction)[1]);left[x,y,z]=(color,ni)
 # Short connector enters the untouched hull at y=12, bridging the pod root.
 for y in range(10,13):
  for dx in (-1,0,1):
   for dz in (-1,0,1):
    p=(cx+dx,y,int(round(cz))+dz)
    if p in model:continue
    direction=np.array((float(dx),0.,float(dz)))
    if np.linalg.norm(direction)==0:direction=np.array((0.,0.,1.))
    direction/=np.linalg.norm(direction);left[p]=(28,int(nt.query(direction)[1]))
 for p,v in left.items():
  model[p]=v
  x,y,z=p;c,n=v;direction=normals[n].copy();direction[1]*=-1
  model[x,59-y,z]=(c,int(nt.query(direction)[1]))
 assert all(model[(x,59-y,z)][0]==c for (x,y,z),(c,n) in left.items())
 summaries.append({'pair_x':cx,'radius':6.6,'pod_y_range':[3,9],'mirrored_voxels_per_side':len(left),'exact_geometry_and_color_symmetry':True})
assert all(model[p]==v for p,v in original.items() if p not in removed and p in model and min(p[1],59-p[1])>12)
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
sheet.save(OUT/'zep6_对称涡扇八方向总览.png');comp.save(OUT/'zep6_涡扇对称修正对比.png');(OUT/'zep6_fans_report.json').write_text(json.dumps({'fan_changes':summaries,'strict_left_right_mirror':True,'outside_assemblies_unchanged':True,'roundtrip_exact':True},indent=2));print(summaries)

