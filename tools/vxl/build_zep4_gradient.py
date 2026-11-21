"""Build ZEP4 with per-plate darkening toward the bow; N is RGB units per plate."""
from pathlib import Path
import sys,struct,json,argparse,hashlib
import numpy as np
from PIL import Image,ImageDraw
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from launcher_lib.utils.formats.vxl import parse_vxl
from launcher_lib.utils.formats.hva import parse_hva
from launcher_lib.utils.formats.palette import load_pal
from launcher_lib.utils.render.vxl_render import VxlRenderer
ap=argparse.ArgumentParser();ap.add_argument('--factor',type=float,default=2);args=ap.parse_args();N=args.factor
assert N>=0
OUT=ROOT/'extracted_mix'/'基洛夫素材制作';REF=OUT/'reference'
def decode(v):return {(x,y,c['z']):(c['color'],c['normal']) for (x,y),col in v['limbs'][0]['voxels'].items() for c in col}
raw=(OUT/'zep3.vxl').read_bytes();before=parse_vxl(raw);model=decode(before);src=decode(parse_vxl((REF/'zep.vxl').read_bytes()));pal=np.array(load_pal(str(REF/'unittem.pal'))).reshape(256,3)
armor={p:v for p,v in model.items() if v[0] in (55,59,72,73,74,75,76) and (p not in src or v!=src[p]) and p[0]<=104 and p[2]>=15}
def plate(p):
 x,y,z=p;theta=np.arctan2(z-39,y-29.5);sector=int(np.floor((theta+np.pi)/(np.pi/4)));return sector,(x+(sector%2)*6)//14
first={}
for p in armor:
 s,k=plate(p);first[s]=min(first.get(s,k),k)
replacements={};mapping={};tail=[]
for p,(c,n) in armor.items():
 sector,k=plate(p);distance=k-first[sector];amount=N*distance
 if distance==0:tail.append(p);replacements[p]=c;continue
 candidates=np.arange(c,80 if 64<=c<=79 else 64)
 target=np.maximum(pal[c]-amount,0)
 new=int(candidates[np.argmin(((pal[candidates]-target)**2).sum(axis=1))]);replacements[p]=new
 mapping[f'{c}/distance={distance}']={'old_rgb':pal[c].tolist(),'new_index':new,'new_rgb':pal[new].tolist(),'target_darken':amount}
result=bytearray(raw);ss,se,sd=struct.unpack_from('<III',raw,len(raw)-92);X,Y,Z=raw[-4:-1];changed=0
for j in range(X*Y):
 start=struct.unpack_from('<i',raw,830+ss+j*4)[0];end=struct.unpack_from('<i',raw,830+se+j*4)[0]
 if start<0:continue
 pos=830+sd+start;stop=830+sd+end;z=0
 while pos<=stop:
  skip,count=raw[pos:pos+2];pos+=2;z+=skip
  for _ in range(count):
   p=(j%X,j//X,z)
   if p in replacements:changed+=result[pos]!=replacements[p];result[pos]=replacements[p]
   pos+=2;z+=1
  pos+=1
fixed=parse_vxl(result);after=decode(fixed)
assert after.keys()==model.keys() and all(after[p][1]==v[1] for p,v in model.items())
assert all(after[p]==model[p] for p in tail)
assert all(after[p]==v for p,v in model.items() if p not in armor)
assert result[:830]==raw[:830] and result[-92:]==raw[-92:]
assert all(np.all(pal[after[p][0]]<=pal[v[0]]) for p,v in armor.items())
(OUT/'zep4.vxl').write_bytes(result);(OUT/'zep4.hva').write_bytes((OUT/'zep3.hva').read_bytes());hva=parse_hva((OUT/'zep4.hva').read_bytes())
rd=OUT/'zep4_八方向渲染';rd.mkdir(exist_ok=True)
sheet=Image.new('RGB',(1920,800),'#20252b');draw=ImageDraw.Draw(sheet);comp=sheet.copy();cd=ImageDraw.Draw(comp)
for i,angle in enumerate(range(0,360,45)):
 im=VxlRenderer.render_vxl(fixed,hva_result=hva,rotation_deg=angle,remap_color='red',pal_path=str(REF/'unittem.pal'),vpl_path=str(REF/'voxels.vpl'),canvas_size=384,crop=False)
 bb=im.getchannel('A').getbbox();assert bb and bb[0]>0 and bb[1]>0 and bb[2]<384 and bb[3]<384
 im.save(rd/f'zep4_{angle:03d}.png');v=im.crop(bb);v=v.resize((v.width*3,v.height*3),Image.Resampling.NEAREST);col=i%4;row=i//4
 sheet.paste(v,(col*480+(480-v.width)//2,row*400+(370-v.height)//2),v);draw.text((col*480+12,row*400+376),f'ZEP4 {angle:03d} deg / N={N:g}',fill='white')
 if angle in (0,90,180,270):
  col=angle//90
  for row,version in enumerate((before,fixed)):
   pic=VxlRenderer.render_vxl(version,hva_result=hva,rotation_deg=angle,remap_color='red',pal_path=str(REF/'unittem.pal'),vpl_path=str(REF/'voxels.vpl'));pic=pic.resize((pic.width*3,pic.height*3),Image.Resampling.NEAREST);comp.paste(pic,(col*480+(480-pic.width)//2,row*400+(370-pic.height)//2),pic);cd.text((col*480+12,row*400+376),f'ZEP{row+3} {angle:03d} deg',fill='white')
 print('rendered',angle,flush=True)
sheet.save(OUT/'zep4_八方向总览.png');comp.save(OUT/'zep3_zep4_装甲渐深对比.png')
report={'input':'zep3.vxl','output':'zep4.vxl','factor_N':N,'distance_unit':'longitudinal plate step, using original staggered panel divisions','formula':'target_RGB=max(original_RGB-N*plate_distance,0); nearest darker same-ramp game palette entry','palette_quantization':'small changes may map to the same index','armor_voxels':len(armor),'changed_color_voxels':changed,'tail_plate_voxels_preserved':len(tail),'geometry_normals_nonarmor_unchanged':True,'mapping':mapping,'sha256':hashlib.sha256(result).hexdigest()}
(OUT/'zep4_gradient_report.json').write_text(json.dumps(report,indent=2));print({k:v for k,v in report.items() if k!='mapping'})
