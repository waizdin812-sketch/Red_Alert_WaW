"""Replace ZEP5 dorsal lamp with a red swept dorsal fin, producing ZEP6."""
from pathlib import Path
from collections import defaultdict,Counter
import sys,ast,struct,json,math,hashlib
import numpy as np
from scipy.spatial import cKDTree
from PIL import Image,ImageDraw
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from launcher_lib.utils.formats.vxl import parse_vxl
from launcher_lib.utils.formats.hva import parse_hva
from launcher_lib.utils.render.vxl_render import VxlRenderer
OUT=ROOT/'extracted_mix'/'基洛夫素材制作';REF=OUT/'reference'
def decode(v):return {(x,y,c['z']):(c['color'],c['normal']) for (x,y),col in v['limbs'][0]['voxels'].items() for c in col}
raw=(OUT/'zep5.vxl').read_bytes();before=parse_vxl(raw);original=decode(before);model=original.copy()
tree=ast.parse((ROOT/'launcher_lib/utils/render/vxl_render.py').read_text(encoding='utf-8'));normals=np.array(next(ast.literal_eval(n.value) for n in ast.walk(tree) if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='_GAME_NORMALS' for t in n.targets)));nt=cKDTree(normals)
lamp={p:v for p,v in original.items() if 38<=p[0]<=50 and 25<=p[1]<=34 and p[2]>=56}
assert len(lamp)>200
lamp_red=[(c,n) for c,n in lamp.values() if 16<=c<=31];assert len(lamp_red)>80
# Learn the original red light's directional material distribution; the same
# Westwood normal table and hemisphere conventions are used on the new fin.
red_normals=np.array([normals[n] for c,n in lamp_red]);red_colors=np.array([c for c,n in lamp_red]);redtree=cKDTree(red_normals)
for p in lamp:del model[p]
# Remove the short red pedestal below the head, retaining the surrounding hull.
for p,(c,n) in list(model.items()):
 if 44<=p[0]<=48 and 27<=p[1]<=32 and 53<=p[2]<=55 and 16<=c<=31:del model[p]
removed=set(original)-set(model)
# Swept shark-fin side outline: tail is low X; nose is high X.
outline=[(29,51),(29,71),(62,51)]
mask=Image.new('1',(136,76));ImageDraw.Draw(mask).polygon(outline,fill=1)
occupied=set()
for x in range(29,63):
 for z in range(51,72):
  if not mask.getpixel((x,z)):continue
  # Tapered symmetric thickness, broad at the root and thin at the tip.
  half=4.0-.10*(z-51)
  for y in range(25,35):
   if abs(y-29.5)<=half and (x,y,z) not in model:occupied.add((x,y,z))
# Use the tapered implicit surface for broad faces, and the nearest side-outline
# segment for exposed rim normals. This avoids a single constant fin normal.
segments=[]
for i,a in enumerate(outline):
 b=outline[(i+1)%len(outline)];a=np.array(a,dtype=float);b=np.array(b,dtype=float);segments.append((a,b))
def rim(p):
 q=np.array((p[0],p[2]),float);best=None
 for a,b in segments:
  d=b-a;t=np.clip(np.dot(q-a,d)/np.dot(d,d),0,1);distance=np.linalg.norm(q-a-t*d)
  # Polygon ordered clockwise in X/Z view: left normal points out.
  outward=np.array((-d[1],d[0]));outward/=np.linalg.norm(outward)
  if best is None or distance<best[0]:best=(distance,outward)
 return best
roles=Counter();fin={}
for p in occupied:
 x,y,z=p;sign=1 if y>29.5 else -1
 direction=np.array((0.,float(sign),.10))
 distance,r=rim(p)
 # Rim-facing surface is strongest near the outline; broad side faces keep
 # their own lateral direction and a subtle upward taper normal.
 if distance<1.1:
  direction=np.array((r[0],sign*.38,r[1]));role='rim'
 elif distance<2.1:
  direction=np.array((r[0]*.42,sign,r[1]*.42+.10));role='bevel'
 else:role='side'
 direction/=np.linalg.norm(direction);ni=int(nt.query(direction)[1])
 d,idx=redtree.query(direction,k=min(12,len(lamp_red)));weights=1/np.maximum(d,.12)**2
 votes=defaultdict(float)
 for ii,w in zip(idx,weights):votes[int(red_colors[ii])]+=float(w)
 color=max(votes,key=votes.get)
 fin[p]=(color,ni);roles[role]+=1
model.update(fin)
X,Y,Z=raw[-4:-1];assert max(p[2] for p in model)<Z
cols=defaultdict(list)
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
assert all(model[p]==v for p,v in original.items() if p not in removed)
assert all(16<=c<=31 for c,n in fin.values())
assert (OUT/'zep5.vxl').read_bytes()==raw
(OUT/'zep6.vxl').write_bytes(result);(OUT/'zep6.hva').write_bytes((OUT/'zep5.hva').read_bytes());hva=parse_hva((OUT/'zep6.hva').read_bytes());rd=OUT/'zep6_八方向渲染';rd.mkdir(exist_ok=True)
sheet=Image.new('RGB',(1920,880),'#20252b');draw=ImageDraw.Draw(sheet);comparison=sheet.copy();cd=ImageDraw.Draw(comparison)
for i,angle in enumerate(range(0,360,45)):
 im=VxlRenderer.render_vxl(fixed,hva_result=hva,rotation_deg=angle,remap_color='red',pal_path=str(REF/'unittem.pal'),vpl_path=str(REF/'voxels.vpl'),canvas_size=384,crop=False)
 bb=im.getchannel('A').getbbox();assert bb and bb[0]>0 and bb[1]>0 and bb[2]<384 and bb[3]<384
 im.save(rd/f'zep6_{angle:03d}.png');pic=im.crop(bb);pic=pic.resize((pic.width*3,pic.height*3),Image.Resampling.NEAREST);col=i%4;row=i//4
 sheet.paste(pic,(col*480+(480-pic.width)//2,row*440+(410-pic.height)//2),pic);draw.text((col*480+12,row*440+416),f'ZEP6 {angle:03d} deg',fill='white')
 if angle in (0,90,180,270):
  col=angle//90
  for row,version in enumerate((before,fixed)):
   pic=VxlRenderer.render_vxl(version,hva_result=hva,rotation_deg=angle,remap_color='red',pal_path=str(REF/'unittem.pal'),vpl_path=str(REF/'voxels.vpl'));pic=pic.resize((pic.width*3,pic.height*3),Image.Resampling.NEAREST);comparison.paste(pic,(col*480+(480-pic.width)//2,row*440+(410-pic.height)//2),pic);cd.text((col*480+12,row*440+416),f'ZEP{row+5} {angle:03d} deg',fill='white')
 print('rendered',angle,flush=True)
sheet.save(OUT/'zep6_渐厚背鳍八方向总览.png');comparison.save(OUT/'zep5_zep6_渐厚背鳍对比.png')
report={'removed_lamp_and_pedestal_voxels':len(removed),'fin_added_voxels':len(fin),'fin_bounds':[np.min(list(fin),axis=0).tolist(),np.max(list(fin),axis=0).tolist()],'normal_roles':dict(roles),'nominal_thickness_top_bottom':[4,8],'triangle_outline_xz':outline,'fin_normal_indices':len(set(n for c,n in fin.values())),'fin_colors':dict(Counter(c for c,n in fin.values())),'outside_replacement_unchanged':True,'roundtrip_exact':True,'zep5_unchanged':True,'sha256':hashlib.sha256(result).hexdigest()}
(OUT/'zep6_fin_report.json').write_text(json.dumps(report,indent=2));print(report)



