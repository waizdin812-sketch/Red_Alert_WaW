"""Remove the raised aft hoop from the existing ZEP2; retain all other edits."""
from pathlib import Path
from collections import defaultdict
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
path=OUT/'zep2.vxl';backup=OUT/'backup_before_band_removal';backup.mkdir(exist_ok=True)
if not (backup/'zep2.vxl').exists():
 (backup/'zep2.vxl').write_bytes(path.read_bytes());(backup/'zep2.hva').write_bytes((OUT/'zep2.hva').read_bytes())
raw=(backup/'zep2.vxl').read_bytes();before=parse_vxl(raw);source=decode(parse_vxl((REF/'zep.vxl').read_bytes()));model=decode(before);original=model.copy()
tree=ast.parse((ROOT/'launcher_lib/utils/render/vxl_render.py').read_text(encoding='utf-8'))
normals=next(ast.literal_eval(n.value) for n in ast.walk(tree) if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='_GAME_NORMALS' for t in n.targets));nt=cKDTree(normals)
hoop={p:v for p,v in source.items() if p[0] in (43,44) and p[2]>=15 and v[0] in (24,25,26,27,28)}
targets=set()
for (x,y,z),v in hoop.items():
 theta=math.atan2(z-39,y-29.5)
 for depth in range(1,9):
  p=(x,y+int(round(math.cos(theta)*depth)),z+int(round(math.sin(theta)*depth)))
  if 0<=p[1]<60 and 0<=p[2]<80:targets.add(p)
for p in targets:
 if p in source:model[p]=source[p]
 else:model.pop(p,None)
raised={}
for (x,y,z),v in hoop.items():
 theta=math.atan2(z-39,y-29.5);sector=int(math.floor((theta+math.pi)/(math.pi/4)));angle=-math.pi+(sector+.5)*(math.pi/4)
 direction=np.array((0.,math.cos(angle),math.sin(angle)));ni=int(nt.query(direction)[1]);shifted=x+(sector%2)*6;panel=shifted//14;phase=shifted%14;angular=(theta+math.pi)%(math.pi/4)
 color=(73,74,75,74)[panel%4]
 if phase<=1 or angular<.035:color=59
 elif phase==2 or angular<.075:color=72
 elif phase in (4,10) and .14<angular<.19:color=55
 model[x,y,z]=(color,ni)
 if not any(tuple(np.array((x,y,z))+np.eye(3,dtype=int)[a]*s) not in source for a in range(3) for s in (-1,1)):continue
 for depth in np.arange(.5,(3 if color!=59 else 2)+.25,.5):
  p=tuple(np.array((x,y,z))+np.rint(direction*depth).astype(int))
  if all(0<=p[i]<(136,60,76)[i] for i in range(3)):raised[p]=(color,ni)
for p,v in raised.items():
 if p not in model:model[p]=v
assert all(model.get(p)==v for p,v in original.items() if p[0] not in (43,44))
assert not any(c in range(24,29) for (x,y,z),(c,n) in model.items() if x in (43,44) and z>=15)
X,Y,Z=raw[-4:-1];columns=defaultdict(list)
for x,y,z in model:columns[x,y].append(z)
data=bytearray();starts=[];ends=[]
for y in range(Y):
 for x in range(X):
  zs=sorted(columns[x,y])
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
path.write_bytes(result)
hva=parse_hva((OUT/'zep2.hva').read_bytes());renderdir=OUT/'八方向渲染';renderdir.mkdir(exist_ok=True)
sheet=Image.new('RGB',(1920,800),'#20252b');draw=ImageDraw.Draw(sheet)
comparison=Image.new('RGB',(960,320),'#20252b');cd=ImageDraw.Draw(comparison)
for i,angle in enumerate(range(0,360,45)):
 im=VxlRenderer.render_vxl(fixed,hva_result=hva,rotation_deg=angle,remap_color='red',pal_path=str(REF/'unittem.pal'),vpl_path=str(REF/'voxels.vpl'),canvas_size=384,crop=False)
 assert im is not None and im.getchannel('A').getbbox()
 bbox=im.getchannel('A').getbbox();assert min(bbox)>0 and bbox[2]<384 and bbox[3]<384
 im.save(renderdir/f'zep2_{angle:03d}.png');crop=im.crop(bbox);large=crop.resize((crop.width*3,crop.height*3),Image.Resampling.NEAREST)
 col=i%4;row=i//4;sheet.paste(large,(col*480+(480-large.width)//2,row*400+(370-large.height)//2),large);draw.text((col*480+12,row*400+376),f'{angle:03d} deg',fill='white')
 print('rendered',angle,flush=True)
 if angle in (0,90):
  for j,vxl in enumerate((before,fixed)):
   v=VxlRenderer.render_vxl(vxl,hva_result=hva,rotation_deg=angle,remap_color='red',pal_path=str(REF/'unittem.pal'),vpl_path=str(REF/'voxels.vpl'));v=v.resize((v.width*3,v.height*3),Image.Resampling.NEAREST)
   cx=(angle//90)*480;comparison.paste(v,(cx+(480-v.width)//2,j*160),v);cd.text((cx+8,j*160+136),('BEFORE' if j==0 else 'AFTER')+f' {angle} deg',fill='white')
sheet.save(OUT/'zep2_八方向总览.png');comparison.save(OUT/'zep2_去匝带前后对比.png')
report={'removed_voxels':len(original.keys()-model.keys()),'added_voxels':len(model.keys()-original.keys()),'recolored_voxels':sum(original[p]!=model[p] for p in model.keys()&original.keys()),'only_changed_x':[43,44],'exact_vxl_roundtrip':True,'hva_unchanged':(OUT/'zep2.hva').read_bytes()==(backup/'zep2.hva').read_bytes(),'sha256':hashlib.sha256(result).hexdigest()}
(OUT/'band_removal_report.json').write_text(json.dumps(report,indent=2));print(report)

