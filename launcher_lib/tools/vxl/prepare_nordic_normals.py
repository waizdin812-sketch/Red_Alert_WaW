from pathlib import Path
import sys,json,mmap,ast
from collections import Counter
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from launcher_lib.utils.basereader import MixReader
from launcher_lib.utils.formats.vxl import parse_vxl
from launcher_lib.utils.formats.hva import parse_hva
from launcher_lib.utils.render.vxl_render import VxlRenderer
from PIL import Image,ImageDraw
OUT=ROOT/'extracted_mix'/'北欧三坦克法线重置';REF=OUT/'official_reference';REF.mkdir(exist_ok=True)
needed={stem+suffix+ext for stem in ('mtnk','sref','fv') for suffix in ('','tur','barl') for ext in ('.vxl','.hva')};needed|={'unittem.pal','voxels.vpl'};found={}
for path in (ROOT/'ra2.mix',ROOT/'ra2md.mix'):
 with path.open('rb') as f:
  mm=mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ);reader=MixReader(mm);readers=[(path.name,reader)]
  for subname in ('local.mix','cache.mix','conquer.mix','generic.mix','localmd.mix','cachemd.mix','conquermd.mix','genericmd.mix'):
   e=reader.hash_map.get(reader.filename_to_key(subname))
   if e:readers.append((path.name+'/'+subname,MixReader(bytes(reader.read(e)))))
  for source,r in readers:
   for name in sorted(needed-found.keys()):
    e=r.hash_map.get(r.filename_to_key(name))
    if e:(REF/name).write_bytes(bytes(r.read(e)));found[name]=source
  del readers,reader;mm.close()
(REF/'sources.json').write_text(json.dumps(found,indent=2));print('official',found)
backup=OUT/'original_backup';backup.mkdir(exist_ok=True)
for stem in ('aawt','apwt','wt'):
 for ext in ('.vxl','.hva'):
  p=OUT/(stem+ext)
  if not (backup/p.name).exists():(backup/p.name).write_bytes(p.read_bytes())
for path in list(backup.glob('*.vxl'))+list(REF.glob('*.vxl')):
 v=parse_vxl(path.read_bytes());print(path.name,[(l['name'],(l['x_size'],l['y_size'],l['z_size']),l['norm_type'],sum(len(c) for c in l['voxels'].values()),Counter(c['normal'] for col in l['voxels'].values() for c in col).most_common(5)) for l in v['limbs']])
sheet=Image.new('RGB',(1440,400),'#20252b');d=ImageDraw.Draw(sheet)
for j,stem in enumerate(('aawt','apwt','wt')):
 v=parse_vxl((backup/(stem+'.vxl')).read_bytes());h=parse_hva((backup/(stem+'.hva')).read_bytes())
 for i,angle in enumerate((0,90,180,270)):
  im=VxlRenderer.render_vxl(v,hva_result=h,rotation_deg=angle,remap_color='red',pal_path=str(REF/'unittem.pal'),vpl_path=str(REF/'voxels.vpl'),canvas_size=512)
  im=im.resize((im.width*3,im.height*3),Image.Resampling.NEAREST);sheet.paste(im,(j*480+(480-im.width)//2,i*100+(85-im.height)//2),im);d.text((j*480+8,i*100+84),f'{stem} {angle}',fill='white')
sheet.save(OUT/'baseline_inspection.png')
