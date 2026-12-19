"""Create ZEP3 by transferring a smooth normal field from the original ZEP hull."""
from pathlib import Path
import ast,sys,struct,json,hashlib
import numpy as np
from scipy.spatial import cKDTree
from PIL import Image,ImageDraw
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from launcher_lib.utils.formats.vxl import parse_vxl
from launcher_lib.utils.formats.hva import parse_hva
from launcher_lib.utils.render.vxl_render import VxlRenderer
OUT=ROOT/'extracted_mix'/'基洛夫素材制作';REF=OUT/'reference'
def decode(v):return {(x,y,c['z']):(c['color'],c['normal']) for (x,y),col in v['limbs'][0]['voxels'].items() for c in col}
raw=(OUT/'zep2.vxl').read_bytes();v2=parse_vxl(raw);original=parse_vxl((REF/'zep.vxl').read_bytes());src=decode(original);model=decode(v2)
astree=ast.parse((ROOT/'launcher_lib/utils/render/vxl_render.py').read_text(encoding='utf-8'))
normals=np.array(next(ast.literal_eval(n.value) for n in ast.walk(astree) if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='_GAME_NORMALS' for t in n.targets)))
nt=cKDTree(normals)
features=[];directions=[]
def feature(p):
 x,y,z=p;theta=np.arctan2(z-39,y-29.5)
 return (x/8,np.cos(theta)*4,np.sin(theta)*4)
for p,(c,n) in src.items():
 x,y,z=p;r,g,b=original['palette'][c]
 if not (x<=109 and z>=15 and r>g>b and r>45 and g>40):continue
 radial=np.array((0.,y-29.5,z-39));radial/=max(np.linalg.norm(radial),1e-9)
 # Exclude normals on seams, internal faces, machinery and fins.
 if np.dot(normals[n],radial)<.85:continue
 features.append(feature(p));directions.append(normals[n])
assert len(features)>5000
field=cKDTree(features);directions=np.array(directions)
# The armour generator only modifies the gold envelope and adds plate voxels.
# Compare exact coordinates/material/normal to avoid touching original machinery.
armor_colors={55,59,72,73,74,75,76}
armor=[p for p,v in model.items() if v[0] in armor_colors and (p not in src or v!=src[p]) and p[0]<=104 and p[2]>=15]
dist,idx=field.query(np.array([feature(p) for p in armor]),k=24)
weights=1/np.maximum(dist,.12)**2
smooth=(directions[idx]*weights[:,:,None]).sum(axis=1)/weights.sum(axis=1)[:,None]
smooth/=np.linalg.norm(smooth,axis=1)[:,None]
indices=nt.query(smooth)[1]
replacements={p:int(n) for p,n in zip(armor,indices)}
# Patch normal bytes in place; preserve the complete occupancy, colours, span
# tables, dimensions, transforms, bounds and palette byte for byte.
result=bytearray(raw);bodyoff=830;tailoff=len(raw)-92
ss,se,sd=struct.unpack_from('<III',raw,tailoff);X,Y,Z=raw[-4:-1];changed=0
for j in range(X*Y):
 start=struct.unpack_from('<i',raw,bodyoff+ss+j*4)[0];end=struct.unpack_from('<i',raw,bodyoff+se+j*4)[0]
 if start<0:continue
 pos=bodyoff+sd+start;stop=bodyoff+sd+end;z=0
 while pos<=stop:
  skip,count=raw[pos:pos+2];pos+=2;z+=skip
  for k in range(count):
   p=(j%X,j//X,z)
   if p in replacements:
    ni=replacements[p];changed+=result[pos+1]!=ni;result[pos+1]=ni
   pos+=2;z+=1
  pos+=1
v3=parse_vxl(result);fixed=decode(v3)
assert model.keys()==fixed.keys()
assert all(fixed[p][0]==v[0] for p,v in model.items())
assert all(fixed[p]==v for p,v in model.items() if p not in replacements)
assert len(result)==len(raw) and result[:830]==raw[:830] and result[-92:]==raw[-92:]
(OUT/'zep3.vxl').write_bytes(result);(OUT/'zep3.hva').write_bytes((OUT/'zep2.hva').read_bytes())
hva=parse_hva((OUT/'zep3.hva').read_bytes());rd=OUT/'zep3_八方向渲染';rd.mkdir(exist_ok=True)
sheet=Image.new('RGB',(1920,800),'#20252b');draw=ImageDraw.Draw(sheet)
comparison=Image.new('RGB',(1920,800),'#20252b');cd=ImageDraw.Draw(comparison)
for i,angle in enumerate(range(0,360,45)):
 im=VxlRenderer.render_vxl(v3,hva_result=hva,rotation_deg=angle,remap_color='red',pal_path=str(REF/'unittem.pal'),vpl_path=str(REF/'voxels.vpl'),canvas_size=384,crop=False)
 assert im is not None;bb=im.getchannel('A').getbbox();assert bb and bb[0]>0 and bb[1]>0 and bb[2]<384 and bb[3]<384
 im.save(rd/f'zep3_{angle:03d}.png');v=im.crop(bb);v=v.resize((v.width*3,v.height*3),Image.Resampling.NEAREST)
 col=i%4;row=i//4;sheet.paste(v,(col*480+(480-v.width)//2,row*400+(370-v.height)//2),v);draw.text((col*480+12,row*400+376),f'ZEP3 {angle:03d} deg',fill='white')
 if angle in (0,90,180,270):
  col=angle//90
  for row,version in enumerate((v2,v3)):
   pic=VxlRenderer.render_vxl(version,hva_result=hva,rotation_deg=angle,remap_color='red',pal_path=str(REF/'unittem.pal'),vpl_path=str(REF/'voxels.vpl'));pic=pic.resize((pic.width*3,pic.height*3),Image.Resampling.NEAREST)
   comparison.paste(pic,(col*480+(480-pic.width)//2,row*400+(370-pic.height)//2),pic);cd.text((col*480+12,row*400+376),f'ZEP{row+2} {angle:03d} deg',fill='white')
 print('rendered',angle,flush=True)
sheet.save(OUT/'zep3_八方向总览.png');comparison.save(OUT/'zep2_zep3_法线对比.png')
report={'source':'reference/zep.vxl','input':'zep2.vxl','output':'zep3.vxl','reference_normal_samples':len(features),'armor_voxels':len(armor),'changed_normal_voxels':changed,'armor_normal_indices_before':len(set(model[p][1] for p in armor)),'armor_normal_indices_after':len(set(fixed[p][1] for p in armor)),'geometry_colors_palette_transforms_unchanged':True,'non_armor_unchanged':True,'hva_identical_to_zep2':True,'sha256':hashlib.sha256(result).hexdigest()}
(OUT/'zep3_normal_report.json').write_text(json.dumps(report,indent=2));print(report)
