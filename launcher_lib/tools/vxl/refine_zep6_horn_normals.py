"""Give the horn coherent hull-derived normal variation, retaining crisp edges."""
from pathlib import Path
import sys,struct,json,hashlib,ast,math
import numpy as np
from scipy.spatial import cKDTree
from PIL import Image,ImageDraw
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from launcher_lib.utils.formats.vxl import parse_vxl
from launcher_lib.utils.formats.hva import parse_hva
from launcher_lib.utils.render.vxl_render import VxlRenderer
OUT=ROOT/'extracted_mix'/'基洛夫素材制作';REF=OUT/'reference';backup=OUT/'backup_before_hull_derived_horn_normals';backup.mkdir(exist_ok=True)
if not (backup/'zep6.vxl').exists():(backup/'zep6.vxl').write_bytes((OUT/'zep6.vxl').read_bytes())
raw=(backup/'zep6.vxl').read_bytes();before=parse_vxl(raw)
def decode(v):return {(x,y,c['z']):(c['color'],c['normal']) for (x,y),col in v['limbs'][0]['voxels'].items() for c in col}
model=decode(before);base=decode(parse_vxl((OUT/'backup_before_rhino_horn'/'zep6.vxl').read_bytes()))
horn={p:v for p,v in model.items() if p not in base and v[0]==75 and 76<=p[0]<=124 and p[2]>=53}
assert len(horn)>400
at=ast.parse((ROOT/'launcher_lib/utils/render/vxl_render.py').read_text(encoding='utf-8'));normals=np.array(next(ast.literal_eval(n.value) for n in ast.walk(at) if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='_GAME_NORMALS' for t in n.targets)));nt=cKDTree(normals)
# Learn local variation along the existing armour's two upper shoulders.
samples=[];vectors=[]
for p,(c,n) in base.items():
 x,y,z=p
 if 70<=x<=104 and 43<=z<=56 and 72<=c<=79 and 4<=abs(y-29.5)<=12:
  samples.append((x,abs(y-29.5)*2));d=normals[n].copy();d[1]=abs(d[1]);vectors.append(d)
field=cKDTree(samples);vectors=np.array(vectors);replacements={}
for p,(c,n) in horn.items():
 x,y,z=p;sign=1 if y>29.5 else -1;height=np.clip((z-53)/18,0,1)
 # Project onto the current hull: variation follows longitudinal plate layout,
 # with a gradual transverse change across the horn, not voxel-scale noise.
 sx=np.clip(76+(x-76)*28/47,70,104);sy=4+8*(1-height)
 distances,idx=field.query((sx,sy*2),k=18);weights=1/np.maximum(distances,1.)**2
 learned=(vectors[idx]*weights[:,None]).sum(0)/weights.sum();learned/=np.linalg.norm(learned)
 # Remove mean orientation; transfer the hull field's coherent changes into
 # the horn's own side basis, avoiding sphere normals on a triangular wedge.
 direction=normals[n].copy();side=abs(direction[1])>.70
 if side:
  target=np.array((learned[0]*.42,sign*(.83+.10*(1-height)),.16+.34*learned[2]))
  target/=np.linalg.norm(target);direction=.35*direction+.65*target
 else:
  variation=np.array((learned[0]*.12,sign*.06,learned[2]*.08));direction+=variation
 direction/=np.linalg.norm(direction);replacements[p]=int(nt.query(direction)[1])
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
assert model.keys()==after.keys() and all(after[p][0]==v[0] for p,v in model.items())
assert all(after[p]==v for p,v in model.items() if p not in horn)
(OUT/'zep6.vxl').write_bytes(result)
# Reuse only the rendering block; all model edits above are scoped to the horn.
r=(ROOT/'tools/vxl/reduce_zep6_armor_relief.py').read_text(encoding='utf-8-sig');r=r[r.index('hva=parse_hva'):r.index("report={'bevel")]
r=r.replace('zep6_装甲低凸起八方向总览.png','zep6_尖角法线优化八方向总览.png').replace('zep6_装甲凸起减弱对比.png','zep6_尖角法线优化对比.png').replace('reduced bevel','hull-derived horn normals')
exec(compile(r,'render_horn_normals','exec'))
report={'horn_voxels':len(horn),'normal_changes':sum(after[p]!=model[p] for p in horn),'hull_normal_samples':len(samples),'horn_normal_indices_before':len(set(n for c,n in horn.values())),'horn_normal_indices_after':len(set(after[p][1] for p in horn)),'geometry_colors_and_other_parts_preserved':True}
(OUT/'zep6_horn_normals_report.json').write_text(json.dumps(report,indent=2));print(report)
