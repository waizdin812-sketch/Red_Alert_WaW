"""Geometry-first Nordic tank normal reset, calibrated using official RA2 models."""
from pathlib import Path
import sys,ast,struct,json,hashlib
import numpy as np
from scipy.ndimage import gaussian_filter,binary_fill_holes,distance_transform_edt,binary_erosion
from scipy.spatial import cKDTree
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from launcher_lib.utils.formats.vxl import parse_vxl
from launcher_lib.utils.formats.hva import parse_hva
from launcher_lib.utils.render.vxl_render import VxlRenderer
OUT=ROOT/'extracted_mix'/'北欧三坦克法线重置';REF=OUT/'official_reference';BACK=OUT/'original_backup'
at=ast.parse((ROOT/'launcher_lib/utils/render/vxl_render.py').read_text(encoding='utf-8'));N=np.array(next(ast.literal_eval(n.value) for n in ast.walk(at) if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='_GAME_NORMALS' for t in n.targets)));N/=np.linalg.norm(N,axis=1)[:,None];nt=cKDTree(N)
def points(l):return {(x,y,v['z']):(v['color'],v['normal']) for (x,y),col in l['voxels'].items() for v in col}
def field(l,sigma):
 m=points(l);shape=(l['x_size']+8,l['y_size']+8,l['z_size']+8);occ=np.zeros(shape,bool);p=np.array(list(m));q=p+4;occ[tuple(q.T)]=1
 solid=binary_fill_holes(occ);surf=occ&~binary_erosion(solid);surfq=np.argwhere(surf)
 # Density gradients at two scales suppress staircase artefacts; narrow barrels
 # use the smaller scale so adjacent structures do not bend their normals.
 gradients=np.stack([-gaussian_filter(solid.astype(float),sigma,order=tuple(1 if i==a else 0 for i in range(3))) for a in range(3)],axis=-1)
 g=gradients[tuple(surfq.T)];g/=np.maximum(np.linalg.norm(g,axis=1,keepdims=True),1e-9)
 return m,p,q,surfq,g,solid
refs=[]
for path in sorted(REF.glob('*.vxl')):
 v=parse_vxl(path.read_bytes())
 for l in v['limbs']:refs.append((path.name,l))
cal=[]
for sigma in (.8,1.1,1.4):
 errs=[]
 for name,l in refs:
  m,p,q,sq,g,solid=field(l,sigma);old=np.array([m[tuple(t-4)][1] for t in sq]);dots=(g*N[old]).sum(1);errs.extend(np.degrees(np.arccos(np.clip(dots,-1,1))))
 cal.append({'sigma':sigma,'median_error_degrees':float(np.median(errs)),'mean_error_degrees':float(np.mean(errs))})
sigma=min(cal,key=lambda d:d['mean_error_degrees'])['sigma'];print('calibration',cal,'chosen',sigma,flush=True)
# A directional dictionary learned from actual official surface normals.
G=[];T=[]
for name,l in refs:
 m,p,q,sq,g,solid=field(l,sigma);old=np.array([m[tuple(t-4)][1] for t in sq]);target=N[old];agreement=(g*target).sum(1)
 good=agreement>np.cos(np.radians(30));G.extend(g[good]);T.extend(target[good])
G=np.array(G);T=np.array(T);gt=cKDTree(G)
reports=[]
for stem in ('aawt','apwt','wt'):
 raw=(BACK/(stem+'.vxl')).read_bytes();v=parse_vxl(raw);result=bytearray(raw);patches={};stats=[]
 for li,l in enumerate(v['limbs']):
  m,p,q,sq,g,solid=field(l,sigma)
  # Flat fitted neighbourhoods receive coherent plane normals. At corners or
  # curved surfaces retain multiscale gradients to avoid merging distinct faces.
  surface_tree=cKDTree(sq);refined=g.copy();planar=0
  for i,point in enumerate(sq):
   ids=surface_tree.query_ball_point(point,2.5)
   if len(ids)<7:continue
   pts=sq[ids].astype(float);cov=np.cov(pts.T);e,vec=np.linalg.eigh(cov)
   if e[1]>.25 and e[0]/max(e.sum(),1e-9)<.025:
    n=vec[:,0]
    if np.dot(n,g[i])<0:n=-n
    if np.dot(n,g[i])>.78:refined[i]=.85*n+.15*g[i];planar+=1
  refined/=np.maximum(np.linalg.norm(refined,axis=1,keepdims=True),1e-9)
  ds,ids=gt.query(refined,k=24);w=1/np.maximum(ds,.055)**2;learned=(T[ids]*w[:,:,None]).sum(1)/w.sum(1)[:,None];learned/=np.linalg.norm(learned,axis=1,keepdims=True)
  final=.82*refined+.18*learned;final/=np.linalg.norm(final,axis=1,keepdims=True)
  # Official almost-axial surfaces use stable canonical directions, avoiding
  # voxel-to-voxel shimmer on roofs, track sides and turret walls.
  for a in range(3):
   mask=np.abs(final[:,a])>np.cos(np.radians(10));sgn=np.sign(final[mask,a]);final[mask]=0;final[mask,a]=sgn
  nearest=surface_tree.query(q,k=1)[1];norm_indices=nt.query(final[nearest])[1]
  patches[li]={tuple(pt):int(ni) for pt,ni in zip(p,norm_indices)}
  stats.append({'limb':l['name'],'voxels':len(p),'surface_voxels':len(sq),'plane_fit_voxels':planar,'normal_changes':sum(m[tuple(pt)][1]!=int(ni) for pt,ni in zip(p,norm_indices))})
 # In-place normal-byte edits preserve geometry, colours, transforms and spans.
 nlimbs=len(v['limbs']);bodyoff=802+28*nlimbs
 for li,l in enumerate(v['limbs']):
  tailoff=len(raw)-92*nlimbs+92*li;ss,se,sd=struct.unpack_from('<III',raw,tailoff)
  for j in range(l['x_size']*l['y_size']):
   start=struct.unpack_from('<i',raw,bodyoff+ss+4*j)[0];end=struct.unpack_from('<i',raw,bodyoff+se+4*j)[0]
   if start<0:continue
   pos=bodyoff+sd+start;stop=bodyoff+sd+end;z=0
   while pos<=stop:
    skip,count=raw[pos:pos+2];pos+=2;z+=skip
    for _ in range(count):
     key=(j%l['x_size'],j//l['x_size'],z);result[pos+1]=patches[li][key];pos+=2;z+=1
    pos+=1
 check=parse_vxl(result)
 for old,new in zip(v['limbs'],check['limbs']):
  a=points(old);b=points(new);assert a.keys()==b.keys() and all(a[p][0]==b[p][0] for p in a)
 assert result[:bodyoff]==raw[:bodyoff] and result[-92*nlimbs:]==raw[-92*nlimbs:]
 (OUT/(stem+'.vxl')).write_bytes(result)
 assert (OUT/(stem+'.hva')).read_bytes()==(BACK/(stem+'.hva')).read_bytes()
 reports.append({'model':stem,'limbs':stats,'only_normal_bytes_changed':True,'sha256':hashlib.sha256(result).hexdigest()});print('RESET',stem,stats,flush=True)
(OUT/'normal_reset_report.json').write_text(json.dumps({'official_sources':json.loads((REF/'sources.json').read_text()),'calibration':cal,'sigma':sigma,'reference_good_samples':len(G),'models':reports},indent=2))
# Render eight directions with consistent canvas, lighting, palette and remap.
try:font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',20)
except OSError:font=ImageFont.load_default()
all_sheet=Image.new('RGB',(1920,1440),'#20252b');ad=ImageDraw.Draw(all_sheet)
for unit,stem in enumerate(('aawt','apwt','wt')):
 old=parse_vxl((BACK/(stem+'.vxl')).read_bytes());new=parse_vxl((OUT/(stem+'.vxl')).read_bytes());h=parse_hva((OUT/(stem+'.hva')).read_bytes());rd=OUT/(stem+'_八方向');rd.mkdir(exist_ok=True)
 sheet=Image.new('RGB',(1920,960),'#20252b');d=ImageDraw.Draw(sheet)
 for i,angle in enumerate(range(0,360,45)):
  ims=[]
  for row,version in enumerate((old,new)):
   im=VxlRenderer.render_vxl(version,hva_result=h,rotation_deg=angle,remap_color='red',pal_path=str(REF/'unittem.pal'),vpl_path=str(REF/'voxels.vpl'),canvas_size=512,crop=False)
   bb=im.getchannel('A').getbbox();assert bb and bb[0]>0 and bb[1]>0 and bb[2]<512 and bb[3]<512
   im.save(rd/f'{stem}_{angle:03d}_{"before" if row==0 else "after"}.png');ims.append(im)
  bbox=tuple((min if k<2 else max)(im.getchannel('A').getbbox()[k] for im in ims) for k in range(4))
  for row,im in enumerate(ims):
   crop=im.crop(bbox);pic=crop.resize((crop.width*3,crop.height*3),Image.Resampling.NEAREST);col=i%4;rr=(i//4)*2+row
   assert pic.width<480 and pic.height<205
   sheet.paste(pic,(col*480+(480-pic.width)//2,rr*240+(205-pic.height)//2),pic);d.text((col*480+12,rr*240+208),f'{stem.upper()} {angle:03d}° '+('修改前' if row==0 else '法线重置后'),font=font,fill='white')
   if angle in (0,90,180,270):
    ac=angle//90;ar=unit*2+row;all_sheet.paste(pic,(ac*480+(480-pic.width)//2,ar*240+(205-pic.height)//2),pic);ad.text((ac*480+12,ar*240+208),f'{stem.upper()} {angle:03d}° '+('修改前' if row==0 else '法线重置后'),font=font,fill='white')
 sheet.save(OUT/(stem+'_法线重置八方向对比.png'));print('RENDERED',stem,flush=True)
all_sheet.save(OUT/'三坦克_法线重置总对比.png')
# Official references with their native multipart assembly, for style review.
off=Image.new('RGB',(1440,720),'#20252b');d=ImageDraw.Draw(off)
for col,(stem,name) in enumerate((('mtnk','官方幻影坦克'),('sref','官方光棱坦克'),('fv','官方多功能步兵车'))):
 extras=[]
 for suffix in ('tur','barl'):
  path=REF/(stem+suffix+'.vxl')
  if path.exists():extras.append((parse_vxl(path.read_bytes()),parse_hva((REF/(stem+suffix+'.hva')).read_bytes())))
 for row,angle in enumerate((0,90,225)):
  im=VxlRenderer.render_vxl(parse_vxl((REF/(stem+'.vxl')).read_bytes()),hva_result=parse_hva((REF/(stem+'.hva')).read_bytes()),extra_vxls=extras,rotation_deg=angle,remap_color='red',pal_path=str(REF/'unittem.pal'),vpl_path=str(REF/'voxels.vpl'))
  im=im.resize((im.width*3,im.height*3),Image.Resampling.NEAREST);off.paste(im,(col*480+(480-im.width)//2,row*240+(205-im.height)//2),im);d.text((col*480+12,row*240+208),name+f' {angle}°',font=font,fill='white')
off.save(OUT/'官方法线风格参照.png');print('DONE',flush=True)
