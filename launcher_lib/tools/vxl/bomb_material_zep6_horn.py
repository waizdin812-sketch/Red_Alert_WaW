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
OUT=ROOT/'extracted_mix'/'基洛夫素材制作';REF=OUT/'reference';backup=OUT/'backup_before_bomb_color_horn';backup.mkdir(exist_ok=True)
if not (backup/'zep6.vxl').exists():(backup/'zep6.vxl').write_bytes((OUT/'zep6.vxl').read_bytes())
raw=(backup/'zep6.vxl').read_bytes();before=parse_vxl(raw)
def decode(v):return {(x,y,c['z']):(c['color'],c['normal']) for (x,y),col in v['limbs'][0]['voxels'].items() for c in col}
model=decode(before);base=decode(parse_vxl((OUT/'backup_before_rhino_horn'/'zep6.vxl').read_bytes()))
horn={p:v for p,v in model.items() if p not in base and v[0]==75 and 76<=p[0]<=124 and p[2]>=53}
assert len(horn)>400
at=ast.parse((ROOT/'launcher_lib/utils/render/vxl_render.py').read_text(encoding='utf-8'));normals=np.array(next(ast.literal_eval(n.value) for n in ast.walk(at) if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='_GAME_NORMALS' for t in n.targets)));nt=cKDTree(normals)
# Samples are limited to the pale hanging bomb cluster, excluding its dark bay.
bombs=[(c,n) for (x,y,z),(c,n) in model.items() if 60<=x<=74 and 27<=y<=31 and 4<=z<=18 and 34<=c<=51]
assert len(bombs)>100
bn=np.array([normals[n] for c,n in bombs]);bc=np.array([c for c,n in bombs]);field=cKDTree(bn)
replacements={};colors={}
for p,(c,n) in horn.items():
 direction=normals[n].copy();sample_direction=direction+np.array((0.,0.,.22));sample_direction/=np.linalg.norm(sample_direction);dist,idx=field.query(sample_direction,k=min(32,len(bombs)));weights=1/np.maximum(dist,.35)**2
 learned=(bn[idx]*weights[:,None]).sum(0);learned/=np.linalg.norm(learned)
 # Small normal adjustment only: preserve horn's sharp facets and silhouette.
 new=.40*direction+.60*learned;new/=np.linalg.norm(new);replacements[p]=int(nt.query(new)[1])
 # Use the same direction-conditioned pale gray material as the actual bombs.
 # Weighted median avoids isolated white specks in the material transfer.
 order=np.argsort(bc[idx]);cum=np.cumsum(weights[order]);color=int(bc[idx][order[np.searchsorted(cum,cum[-1]/2)]])
 colors[p]=color
result=bytearray(raw);ss,se,sd=struct.unpack_from('<III',raw,len(raw)-92);X,Y,Z=raw[-4:-1]
for j in range(X*Y):
 start=struct.unpack_from('<i',raw,830+ss+j*4)[0];end=struct.unpack_from('<i',raw,830+se+j*4)[0]
 if start<0:continue
 pos=830+sd+start;stop=830+sd+end;z=0
 while pos<=stop:
  skip,count=raw[pos:pos+2];pos+=2;z+=skip
  for _ in range(count):
   p=(j%X,j//X,z)
   if p in replacements:result[pos]=colors[p];result[pos+1]=replacements[p]
   pos+=2;z+=1
  pos+=1
fixed=parse_vxl(result);after=decode(fixed)
assert model.keys()==after.keys()
assert all(after[p]==v for p,v in model.items() if p not in horn)
assert all(34<=after[p][0]<=51 for p in horn)
assert result[:830]==raw[:830] and result[-92:]==raw[-92:]
(OUT/'zep6.vxl').write_bytes(result)
r=(ROOT/'tools/vxl/reduce_zep6_armor_relief.py').read_text(encoding='utf-8-sig');r=r[r.index('hva=parse_hva'):r.index("report={'bevel")]
r=r.replace('zep6_装甲低凸起八方向总览.png','zep6_炸弹色尖角八方向总览.png').replace('zep6_装甲凸起减弱对比.png','zep6_炸弹色尖角对比.png').replace('reduced bevel','bomb material horn')
exec(compile(r,'render_bomb_horn','exec'))
report={'horn_voxels':len(horn),'bomb_samples':len(bombs),'normal_changes':sum(after[p][1]!=model[p][1] for p in horn),'colors':sorted(set(colors.values())),'geometry_and_nonhorn_preserved':True}
(OUT/'zep6_bomb_horn_report.json').write_text(json.dumps(report,indent=2));print(report)



