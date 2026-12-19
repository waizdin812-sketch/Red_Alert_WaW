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
OUT=ROOT/'extracted_mix'/'基洛夫素材制作';REF=OUT/'reference';backup=OUT/'backup_before_dark_horn_lower_edge';backup.mkdir(exist_ok=True)
if not (backup/'zep6.vxl').exists():(backup/'zep6.vxl').write_bytes((OUT/'zep6.vxl').read_bytes())
raw=(backup/'zep6.vxl').read_bytes();before=parse_vxl(raw)
def decode(v):return {(x,y,c['z']):(c['color'],c['normal']) for (x,y),col in v['limbs'][0]['voxels'].items() for c in col}
model=decode(before);base=decode(parse_vxl((OUT/'backup_before_rhino_horn'/'zep6.vxl').read_bytes()))
horn={p:v for p,v in model.items() if p not in base and 34<=v[0]<=51 and 76<=p[0]<=124 and p[2]>=53}
assert len(horn)>400
at=ast.parse((ROOT/'launcher_lib/utils/render/vxl_render.py').read_text(encoding='utf-8'));normals=np.array(next(ast.literal_eval(n.value) for n in ast.walk(at) if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='_GAME_NORMALS' for t in n.targets)));nt=cKDTree(normals)
# Lower forward-sloping edge runs from the front base to the tip.
B=np.array((104.,53.));C=np.array((123.,71.));delta=C-B;length=np.linalg.norm(delta)
edge=set()
for p in horn:
 q=np.array((p[0],p[2]));t=np.dot(q-B,delta)/np.dot(delta,delta)
 distance=abs(np.cross(delta,q-B))/length
 if -.02<=t<=1.02 and distance<=1.05:edge.add(p)
assert len(edge)>20
replacements={p:model[p][1] for p in edge};colors={p:58 for p in edge}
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
assert all(after[p][1]==v[1] for p,v in model.items())
assert all(after[p]==v for p,v in model.items() if p not in edge)
assert all(after[p][0]==58 for p in edge)
(OUT/'zep6.vxl').write_bytes(result)
r=(ROOT/'tools/vxl/reduce_zep6_armor_relief.py').read_text(encoding='utf-8-sig');r=r[r.index('hva=parse_hva'):r.index("report={'bevel")]
r=r.replace('zep6_装甲低凸起八方向总览.png','zep6_尖角黑下缘八方向总览.png').replace('zep6_装甲凸起减弱对比.png','zep6_尖角下缘改黑对比.png').replace('reduced bevel','dark lower horn edge')
exec(compile(r,'render_dark_edge','exec'))
print({'lower_edge_voxels':len(edge),'palette_index':58,'geometry_normals_other_colors_preserved':True})
