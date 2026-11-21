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
OUT=ROOT/'extracted_mix'/'基洛夫素材制作';REF=OUT/'reference';backup=OUT/'backup_before_thicker_tail';backup.mkdir(exist_ok=True)
if not (backup/'zep6.vxl').exists():(backup/'zep6.vxl').write_bytes((OUT/'zep6.vxl').read_bytes())
raw=(backup/'zep6.vxl').read_bytes();before=parse_vxl(raw)
def decode(v):return {(x,y,c['z']):(c['color'],c['normal']) for (x,y),col in v['limbs'][0]['voxels'].items() for c in col}
original=decode(before);model=original.copy();src=decode(parse_vxl((REF/'zep.vxl').read_bytes()))
tree=ast.parse((ROOT/'launcher_lib/utils/render/vxl_render.py').read_text(encoding='utf-8'));normals=np.array(next(ast.literal_eval(n.value) for n in ast.walk(tree) if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='_GAME_NORMALS' for t in n.targets)));nt=cKDTree(normals)
from scipy.ndimage import label
mask=np.zeros((136,60,76),bool)
for (x,y,z),(c,n) in original.items():
 if x<=18 and 16<=c<=31:mask[x,y,z]=True
labels,num=label(mask);summaries=[];added=set()
for comp in range(1,num+1):
 points=np.argwhere(labels==comp)
 if len(points)<100:continue
 # Side fins thicken along Z; upper/lower fins thicken along Y.
 center=points.mean(axis=0);axis=2 if abs(center[1]-29.5)>abs(center[2]-38.5) else 1
 radial=1 if axis==2 else 2;groups=defaultdict(list)
 for p in points:groups[int(p[0]),int(p[radial])].append(tuple(int(t) for t in p))
 local_added=0;old_total=0;new_total=0;rounding_carry=0.
 for key,pts in groups.items():
  pts=sorted(pts,key=lambda p:p[axis]);lo=pts[0][axis];hi=pts[-1][axis];mid=(lo+hi)/2;oldlen=hi-lo+1
  wanted=oldlen*.2+rounding_carry;extra=int(np.floor(wanted));rounding_carry=wanted-extra;newlen=oldlen+extra;old_total+=oldlen;new_total+=newlen
  # Alternate the one-voxel rounding bias spatially to avoid a cumulative shift.
  start=int(np.floor(mid-(newlen-1)/2+(.001 if sum(key)%2==0 else .999)))
  for value in range(start,start+newlen):
   p=list(pts[0]);p[axis]=value;p=tuple(p)
   if p in model:continue
   qvalue=mid+(value-mid)/1.2;nearest=min(pts,key=lambda q:abs(q[axis]-qvalue));c,n=original[nearest]
   direction=normals[n].copy();direction[axis]/=1.2;direction/=np.linalg.norm(direction)
   model[p]=(c,int(nt.query(direction)[1]));added.add(p);local_added+=1
 summaries.append({'fin_center':center.round(2).tolist(),'thickness_axis':'XYZ'[axis],'added_voxels':local_added,'discrete_mean_thickness_ratio':new_total/old_total})
assert len(summaries)==4
assert all(model[p]==v for p,v in original.items())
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
sheet.save(OUT/'zep6_加厚尾翼八方向总览.png');comp.save(OUT/'zep6_尾翼加厚对比.png');(OUT/'zep6_tail_thickness_report.json').write_text(json.dumps({'tail_fin_changes':summaries,'target_thickness_scale':1.2,'outside_assemblies_unchanged':True,'roundtrip_exact':True},indent=2));print(summaries)


