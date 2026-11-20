"""Add IS2-style raised armour plates to the original ZEP voxel model."""
from pathlib import Path
from collections import Counter, defaultdict
import ast
import struct
import sys
import numpy as np
from scipy.spatial import cKDTree
from PIL import Image, ImageDraw, ImageFont

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from launcher_lib.utils.formats.vxl import parse_vxl
from launcher_lib.utils.formats.hva import parse_hva
from launcher_lib.utils.render.vxl_render import VxlRenderer
OUT=ROOT/'extracted_mix'
base_raw=(OUT/'zep.vxl').read_bytes(); base=parse_vxl(base_raw); limb=base['limbs'][0]
hva_raw=(OUT/'zep.hva').read_bytes(); hva=parse_hva(hva_raw)
armor=parse_vxl((OUT/'is2.vxl').read_bytes())
armor_counts=Counter(v['color'] for part in armor['limbs'] for col in part['voxels'].values() for v in col)
assert all(i in armor_counts for i in (55,59,72,73,74,75,76))
renderer_ast=ast.parse((ROOT/'launcher_lib/utils/render/vxl_render.py').read_text())
normals=next(ast.literal_eval(n.value) for n in ast.walk(renderer_ast)
 if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='_GAME_NORMALS' for t in n.targets))
normal_tree=cKDTree(normals)
# ZEP tailer dimensions and scale define the original model coordinate system.
tail=base_raw[-92:]
scale=struct.unpack_from('<f',tail,12)[0]
xsize,ysize,zsize=tail[88:91]
source_zsize=zsize
model={(x,y,v['z']):(v['color'],v['normal']) for (x,y),col in limb['voxels'].items() for v in col}
source_model=model.copy()
coords=np.array(list(model),dtype=float)
center=(coords.min(axis=0)+coords.max(axis=0))/2
radius=(coords.max(axis=0)-coords.min(axis=0)+1)/2
# Plate the complete exposed golden hull from stern to bow. Infer each
# surface normal from missing axial neighbours, recolour the original skin,
# then add a three-voxel raised edge so this reads as a full armour shell.
raised={}
armor_colors=(73,74,75,74,76,73)
accent={24,25,26,27,28,61,185,186,187,188,189,190}
for point,(old_color,old_normal) in list(model.items()):
 x,y,z=point
 if x>104 or z<15 or old_color in accent:
  continue
 r,g,b=base['palette'][old_color]
 if not (r>g>b and r>45 and g>40):
  continue
 missing=[]
 for axis in range(3):
  for sign in (-1,1):
   q=list(point);q[axis]+=sign
   if tuple(q) not in model:missing.append((axis,sign))
 theta=np.arctan2(z-39,y-29.5)
 sector=int(np.floor((theta+np.pi)/(np.pi/4)))
 sector_angle=-np.pi+(sector+.5)*(np.pi/4)
 # One stable normal per broad circumferential plate band avoids mottled
 # voxel-to-voxel lighting and makes each armour facet read as a panel.
 direction=np.array((0.0,np.cos(sector_angle),np.sin(sector_angle)))
 # Shorter plates along the hull axis; keep each plate broad around the hull.
 shifted=x+(sector%2)*6
 panel=int(shifted//14);phase=shifted%14
 angular=(theta+np.pi)%(np.pi/4)
 material=(73,74,75,74)[panel%4]
 if phase<=1 or angular<.035:material=59
 elif phase==2 or angular<.075:material=72
 elif phase in (4,10) and .14<angular<.19:material=55
 # Replace the old gold skin so no broad fabric remains between raised plates.
 model[point]=(material,int(normal_tree.query(direction)[1]))
 if not missing:continue
 thickness=3 if material!=59 else 2
 for depth in np.arange(.5,thickness+.25,.5):
  target=tuple(np.array(point)+np.rint(direction*depth).astype(int))
  if all(0<=target[i]<(xsize,ysize,zsize)[i] for i in range(3)):
   raised[target]=(material,int(normal_tree.query(direction)[1]))
# Raise only the original red hoop near the tail (x=43-44 in the ZEP grid).
# Leave the other two hoops entirely to the armour pass.
hoop_surface=[]
for point,(old_color,old_normal) in source_model.items():
 x,y,z=point
 if x not in (43,44) or z<15:
  continue
 if old_color not in (24,25,26,27,28):
  continue
 theta=np.arctan2(z-39,y-29.5)
 direction=np.array((0.0,np.cos(theta),np.sin(theta)))
 ni=int(normal_tree.query(direction)[1])
 hoop_surface.append((point,direction,ni))
for (x,y,z),direction,ni in hoop_surface:
 # Raise the red band well above the armour shell while keeping it at its
 # original axial position; its outside cross-section is charcoal grey.
 width=0
 height=8
 for dx in range(-width,width+1):
  for depth in range(1,height+1):
   target=(x+dx,y+int(round(direction[1]*depth)),z+int(round(direction[2]*depth)))
   if 0<=target[0]<xsize and 0<=target[1]<ysize and 0<=target[2]<80:
    # Red face with a charcoal outer cross-section.
    color=59 if depth==height else old_color
    model[target]=(color,ni)
for point,value in raised.items():
 if point not in model:model[point]=value
assert len(raised)>20000, f'armour coverage too low: {len(raised)}'

# Extend only the Z dimension so raised structures remain inside the declared
# voxel bounds. X/Y, palette, limb, scale, normal type and HVA transform match ZEP.
max_model_z=max(z for x,y,z in model)
zsize=max(zsize,max_model_z+1)
columns=defaultdict(list)
for (x,y,z),value in model.items(): columns[x,y].append(z)
data=bytearray();starts=[];ends=[]
for y in range(ysize):
 for x in range(xsize):
  zs=sorted(columns[x,y])
  if not zs: starts.append(-1);ends.append(-1);continue
  starts.append(len(data));cursor=0;i=0
  while i<len(zs):
   a=zs[i];b=a;i+=1
   while i<len(zs) and zs[i]==b+1:b=zs[i];i+=1
   data+=bytes((a-cursor,b-a+1))
   for z in range(a,b+1):data+=bytes(model[x,y,z])
   data+=bytes((b-a+1,));cursor=b+1
  # OpenRA's reader continues until z reaches z_size. Add a terminal empty
  # span only when a column ends below the declared top layer.
  if cursor<zsize:
   data+=bytes((zsize-cursor,0,0))
  ends.append(len(data)-1)
st=struct.pack(f'<{len(starts)}i',*starts);en=struct.pack(f'<{len(ends)}i',*ends)
body=st+en+data
header=base_raw[:830]
assert len(header)==830
raw=bytearray(header);raw[28:32]=struct.pack('<I',len(body));raw+=body
old_tail=bytearray(base_raw[-92:]);old_tail[:12]=struct.pack('<III',0,len(st),len(st)+len(en));old_tail[90]=zsize;raw+=old_tail
parsed=parse_vxl(raw);assert parsed and len(raw)==830+len(body)+92
hva_path=OUT/'zep2.hva'
# Clone HVA dimensions and matrix, replacing section name only.
hva_out=bytearray(hva_raw);hva_out[24:40]=b'ZEP2'.ljust(16,b'\0')
assert parse_hva(hva_out)
(OUT/'zep2.vxl').write_bytes(raw);hva_path.write_bytes(hva_out)
font=ImageFont.truetype(str(Path.home()/'.local/share/fonts/NotoSansSC.ttf'),18)
canvas=Image.new('RGB',(660,470),'#20252b');draw=ImageDraw.Draw(canvas)
for col,(name,v,h) in enumerate((('zep',base,hva),('zep2',parsed,parse_hva(hva_out)))):
 for row,angle in enumerate((0,90,180,270)):
  im=VxlRenderer.render_vxl(v,hva_result=h,rotation_deg=angle,
      remap_color='red',pal_path=str(OUT/'unittem.pal'),vpl_path=str(OUT/'voxels.vpl'))
  assert im and im.getchannel('A').getbbox()
  if name=='zep2':
   im.save(OUT/f'zep2_{angle}.png')
   if angle==0:
    preview=Image.new('RGB',(max(170,im.width+24),max(150,im.height+42)),'#20252b')
    preview.paste(im,((preview.width-im.width)//2,7),im)
    ImageDraw.Draw(preview).text((10,preview.height-24),'ZEP2 - Armored airship',fill='white')
    preview.save(OUT/'zep2.png')
  canvas.paste(im,(col*330+(330-im.width)//2,row*110+3),im)
  draw.text((col*330+8,row*110+91),f'{name.upper()} {angle}',fill='white')
for col,label in enumerate(('基洛夫空艇','装甲基洛夫空艇二型')):
 w=draw.textlength(label,font=font);draw.text((col*330+(330-w)/2,445),label,font=font,fill='white')
canvas.save(OUT/'zep2_comparison.png')
canvas.resize((1320,940),Image.Resampling.NEAREST).save(OUT/'zep2_comparison_2x.png')
print('ZEP2:',len(model),'voxels;',len(raised),'raised armour voxels;',len(raw),'bytes')
