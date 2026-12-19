"""ZEP5: per-plate faces and bevel normals above recessed seam floors."""
from pathlib import Path
from collections import defaultdict,Counter
import sys,ast,struct,json,hashlib,math
import numpy as np
from scipy.spatial import cKDTree
from PIL import Image,ImageDraw
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from launcher_lib.utils.formats.vxl import parse_vxl
from launcher_lib.utils.formats.hva import parse_hva
from launcher_lib.utils.render.vxl_render import VxlRenderer
OUT=ROOT/'extracted_mix'/'基洛夫素材制作';REF=OUT/'reference'
def decode(v):return {(x,y,c['z']):(c['color'],c['normal']) for (x,y),col in v['limbs'][0]['voxels'].items() for c in col}
raw=(OUT/'zep4.vxl').read_bytes();before=parse_vxl(raw);model=decode(before);v3=decode(parse_vxl((OUT/'zep3.vxl').read_bytes()));source=decode(parse_vxl((REF/'zep.vxl').read_bytes()))
astree=ast.parse((ROOT/'launcher_lib/utils/render/vxl_render.py').read_text(encoding='utf-8'));normals=np.array(next(ast.literal_eval(n.value) for n in ast.walk(astree) if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='_GAME_NORMALS' for t in n.targets)));nt=cKDTree(normals)
armor={p:v for p,v in v3.items() if v[0] in (55,59,72,73,74,75,76) and (p not in source or v!=source[p]) and p[0]<=104 and p[2]>=15}
STEP=math.pi/4
def uv(p):
 x,y,z=p;theta=math.atan2(z-39,y-29.5);sector=int(math.floor((theta+math.pi)/STEP));shift=x+(sector%2)*6
 return sector,shift//14,shift%14,(theta+math.pi)%STEP,theta
faces=defaultdict(list)
for p,(c,n) in armor.items():
 s,k,phase,a,t=uv(p)
 if 4<=phase<=11 and .12<a<STEP-.12:faces[s,k].append(normals[n])
# Each plate receives its own mean original-derived direction. Preserve some
# local curvature on its broad face instead of treating the hull as a cube.
for key,values in list(faces.items()):
 avg=np.mean(values,axis=0);faces[key]=avg/np.linalg.norm(avg)
replacements={};roles=Counter();angles=[];plate_stats=defaultdict(Counter)
for p,(c,n) in armor.items():
 s,k,phase,a,theta=uv(p);base=normals[model[p][1]];center=faces.get((s,k),base);face=.70*center+.30*base;face/=np.linalg.norm(face)
 radial=np.array((0.,math.cos(theta),math.sin(theta)));tangent=np.array((0.,-math.sin(theta),math.cos(theta)));axial=np.array((1.,0.,0.));axial-=np.dot(axial,face)*face;axial/=np.linalg.norm(axial)
 tangent-=np.dot(tangent,face)*face;tangent/=np.linalg.norm(tangent)
 radius=max(math.hypot(p[1]-29.5,p[2]-39),1.);arc=a*radius;width=STEP*radius
 # Analytic raised tile profile: recessed 0..1 seam floor, crisp bevel
 # between the floor and raised face. Derivative signs oppose at each edge.
 # No colour changes, blurred masks or random voxel normals are introduced.
 if c==59 or phase<=1 or arc<.32 or width-arc<.32:
  direction=base;role='recessed_seam_floor'
 else:
  sx=0.;st=0.
  if phase==2:sx=.95
  elif phase==3:sx=.48
  elif phase==12:sx=-.48
  elif phase==13:sx=-.95
  if .32<=arc<1.25:st=.90
  elif 1.25<=arc<2.05:st=.42
  if .32<=width-arc<1.25:st=-.90
  elif 1.25<=width-arc<2.05:st=-.42
  direction=face-sx*axial-st*tangent
  role='beveled_plate_edge' if sx or st else 'individual_plate_face'
 direction/=np.linalg.norm(direction);ni=int(nt.query(direction)[1]);replacements[p]=ni;roles[role]+=1;plate_stats[s,k][role]+=1
 angles.append(math.degrees(math.acos(float(np.clip(np.dot(normals[ni],base),-1,1)))))
result=bytearray(raw);ss,se,sd=struct.unpack_from('<III',raw,len(raw)-92);X,Y,Z=raw[-4:-1]
for j in range(X*Y):
 start=struct.unpack_from('<i',raw,830+ss+j*4)[0];end=struct.unpack_from('<i',raw,830+se+j*4)[0]
 if start<0:continue
 pos=830+sd+start;stop=830+sd+end;z=0
 while pos<=stop:
  skip,count=raw[pos:pos+2];pos+=2;z+=skip
  for _ in range(count):
   p=(j%X,j//X,z)
   if p in replacements:result[pos+1]=replacements[p]
   pos+=2;z+=1
  pos+=1
fixed=parse_vxl(result);after=decode(fixed)
assert after.keys()==model.keys() and all(after[p][0]==v[0] for p,v in model.items())
assert all(after[p]==v for p,v in model.items() if p not in replacements)
assert result[:830]==raw[:830] and result[-92:]==raw[-92:]
assert (OUT/'zep4.vxl').read_bytes()==raw
(OUT/'zep5.vxl').write_bytes(result);(OUT/'zep5.hva').write_bytes((OUT/'zep4.hva').read_bytes());hva=parse_hva((OUT/'zep5.hva').read_bytes());rd=OUT/'zep5_八方向渲染';rd.mkdir(exist_ok=True)
sheet=Image.new('RGB',(1920,800),'#20252b');draw=ImageDraw.Draw(sheet);comparison=sheet.copy();cd=ImageDraw.Draw(comparison)
for i,angle in enumerate(range(0,360,45)):
 im=VxlRenderer.render_vxl(fixed,hva_result=hva,rotation_deg=angle,remap_color='red',pal_path=str(REF/'unittem.pal'),vpl_path=str(REF/'voxels.vpl'),canvas_size=384,crop=False)
 bb=im.getchannel('A').getbbox();assert bb and bb[0]>0 and bb[1]>0 and bb[2]<384 and bb[3]<384
 im.save(rd/f'zep5_{angle:03d}.png');v=im.crop(bb);v=v.resize((v.width*3,v.height*3),Image.Resampling.NEAREST);col=i%4;row=i//4
 sheet.paste(v,(col*480+(480-v.width)//2,row*400+(370-v.height)//2),v);draw.text((col*480+12,row*400+376),f'ZEP5 {angle:03d} deg / plate bevel normals',fill='white')
 if angle in (0,90,180,270):
  col=angle//90
  for row,version in enumerate((before,fixed)):
   pic=VxlRenderer.render_vxl(version,hva_result=hva,rotation_deg=angle,remap_color='red',pal_path=str(REF/'unittem.pal'),vpl_path=str(REF/'voxels.vpl'));pic=pic.resize((pic.width*3,pic.height*3),Image.Resampling.NEAREST);comparison.paste(pic,(col*480+(480-pic.width)//2,row*400+(370-pic.height)//2),pic);cd.text((col*480+12,row*400+376),f'ZEP{row+4} {angle:03d} deg',fill='white')
 print('rendered',angle,flush=True)
sheet.save(OUT/'zep5_八方向总览.png');comparison.save(OUT/'zep4_zep5_装甲厚度法线对比.png')
report={'input':'zep4.vxl','output':'zep5.vxl','method':'individual original-derived plate faces + analytic raised-tile bevel derivatives + recessed seam floors','roles':dict(roles),'plate_groups':len(plate_stats),'normal_changes':sum(after[p][1]!=v[1] for p,v in model.items()),'normal_angle_change_degrees_percentiles':np.percentile(angles,[0,50,90,100]).tolist(),'geometry_colors_nonarmor_preserved':True,'zep4_unchanged':True,'note':'Relief expressed through normals only. Occupancy and silhouette are preserved; no physical depth geometry added.','sha256':hashlib.sha256(result).hexdigest()}
(OUT/'zep5_normal_report.json').write_text(json.dumps(report,indent=2));print(report)
