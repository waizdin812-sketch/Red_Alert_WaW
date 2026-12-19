"""Refine ZEP4 plate seams in place, keeping existing normal and geometry bytes."""
from pathlib import Path
import sys,struct,json,math
import numpy as np
from PIL import Image,ImageDraw
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from launcher_lib.utils.formats.vxl import parse_vxl
from launcher_lib.utils.formats.hva import parse_hva
from launcher_lib.utils.formats.palette import load_pal
from launcher_lib.utils.render.vxl_render import VxlRenderer
OUT=ROOT/'extracted_mix'/'基洛夫素材制作';REF=OUT/'reference';backup=OUT/'backup_before_seam_refinement';backup.mkdir(exist_ok=True)
for name in ('zep4.vxl','zep4.hva'):
 if not (backup/name).exists():(backup/name).write_bytes((OUT/name).read_bytes())
raw=(backup/'zep4.vxl').read_bytes();before=parse_vxl(raw)
def decode(v):return {(x,y,c['z']):(c['color'],c['normal']) for (x,y),col in v['limbs'][0]['voxels'].items() for c in col}
model=decode(before);v3=decode(parse_vxl((OUT/'zep3.vxl').read_bytes()));src=decode(parse_vxl((REF/'zep.vxl').read_bytes()));pal=np.array(load_pal(str(REF/'unittem.pal'))).reshape(256,3)
armor={p:v for p,v in v3.items() if v[0] in (55,59,72,73,74,75,76) and (p not in src or v!=src[p]) and p[0]<=104 and p[2]>=15}
def uv(p):
 x,y,z=p;theta=math.atan2(z-39,y-29.5);s=int(math.floor((theta+math.pi)/(math.pi/4)));shift=x+(s%2)*6;return s,shift//14,shift%14,(theta+math.pi)%(math.pi/4)
first={}
for p in armor:
 s,k,phase,a=uv(p);first[s]=min(first.get(s,k),k)
N=json.loads((OUT/'zep4_gradient_report.json').read_text())['factor_N']
def match(target,gray=False):
 ids=np.arange(48,64) if gray else np.arange(64,80)
 return int(ids[np.argmin(((pal[ids]-target)**2).sum(axis=1))])
replacements={};counts={'narrowed_or_recolored':0,'added_or_defined':0}
for p,(c,n) in armor.items():
 s,k,phase,a=uv(p);distance=k-first[s];base=(73,74,75,74)[k%4];base_rgb=np.maximum(pal[base]-N*distance,0)
 radius=math.hypot(p[1]-29.5,p[2]-39);arc=min(a,math.pi/4-a)*radius
 # Crisp black cores with occasional wider joins; no feathering.
 # Physical arc distance treats both sides of every circumferential join alike.
 shoulder=((k+2*s)%4==0)
 axial_core=phase==0 or (phase==1 and shoulder)
 axial_soft=phase==1 or phase==13
 angular_width=.42+.10*((s+k)%3)
 angular_core=arc<angular_width
 angular_soft=arc<angular_width+.45
 old_seam=c in (59,72)
 near_join=phase in (0,1,2,13) or arc<1.35 or old_seam
 if not near_join:continue
 if axial_core or angular_core:
  new=62
 else:
  new=match(base_rgb)
 # Restore plate colour only at former seam/highlight voxels; keep rivets.
 if c==55 and not (axial_core or angular_core):continue
 replacements[p]=new
 if new!=model[p][0]:
  if old_seam:counts['narrowed_or_recolored']+=1
  else:counts['added_or_defined']+=1
result=bytearray(raw);ss,se,sd=struct.unpack_from('<III',raw,len(raw)-92);X,Y,Z=raw[-4:-1]
for j in range(X*Y):
 start=struct.unpack_from('<i',raw,830+ss+j*4)[0];end=struct.unpack_from('<i',raw,830+se+j*4)[0]
 if start<0:continue
 pos=830+sd+start;stop=830+sd+end;z=0
 while pos<=stop:
  skip,count=raw[pos:pos+2];pos+=2;z+=skip
  for _ in range(count):
   p=(j%X,j//X,z)
   if p in replacements:result[pos]=replacements[p]
   pos+=2;z+=1
  pos+=1
fixed=parse_vxl(result);after=decode(fixed)
assert after.keys()==model.keys() and all(after[p][1]==v[1] for p,v in model.items())
assert all(after[p]==v for p,v in model.items() if p not in replacements)
assert result[:830]==raw[:830] and result[-92:]==raw[-92:]
(OUT/'zep4.vxl').write_bytes(result)
hva=parse_hva((OUT/'zep4.hva').read_bytes());rd=OUT/'zep4_八方向渲染';rd.mkdir(exist_ok=True)
sheet=Image.new('RGB',(1920,800),'#20252b');draw=ImageDraw.Draw(sheet);comp=sheet.copy();cd=ImageDraw.Draw(comp)
for i,angle in enumerate(range(0,360,45)):
 im=VxlRenderer.render_vxl(fixed,hva_result=hva,rotation_deg=angle,remap_color='red',pal_path=str(REF/'unittem.pal'),vpl_path=str(REF/'voxels.vpl'),canvas_size=384,crop=False)
 bb=im.getchannel('A').getbbox();assert bb and bb[0]>0 and bb[1]>0 and bb[2]<384 and bb[3]<384
 im.save(rd/f'zep4_{angle:03d}.png');v=im.crop(bb);v=v.resize((v.width*3,v.height*3),Image.Resampling.NEAREST);col=i%4;row=i//4
 sheet.paste(v,(col*480+(480-v.width)//2,row*400+(370-v.height)//2),v);draw.text((col*480+12,row*400+376),f'ZEP4 {angle:03d} deg / crisp black seams',fill='white')
 if angle in (0,90,180,270):
  col=angle//90
  for row,version in enumerate((parse_vxl((OUT/'backup_before_crisp_seams'/'zep4.vxl').read_bytes()),fixed)):
   pic=VxlRenderer.render_vxl(version,hva_result=hva,rotation_deg=angle,remap_color='red',pal_path=str(REF/'unittem.pal'),vpl_path=str(REF/'voxels.vpl'));pic=pic.resize((pic.width*3,pic.height*3),Image.Resampling.NEAREST);comp.paste(pic,(col*480+(480-pic.width)//2,row*400+(370-pic.height)//2),pic);cd.text((col*480+12,row*400+376),f'{"BEFORE" if row==0 else "AFTER"} {angle:03d} deg',fill='white')
 print('rendered',angle,flush=True)
sheet.save(OUT/'zep4_八方向总览.png');comp.save(OUT/'zep4_清晰黑线前后对比.png')
report={'changed_color_voxels':sum(after[p]!=v for p,v in model.items()),'counts':counts,'geometry_and_normals_preserved':True,'nonarmor_preserved':True,'gradient_factor':N,'seam_width':'one-voxel cores with selected two-voxel joins; hard edges without soft shoulders; symmetric arc-distance circumferential lines'}
(OUT/'zep4_seam_report.json').write_text(json.dumps(report,indent=2));print(report)



