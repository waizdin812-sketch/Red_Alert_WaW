"""Extract and preview three Soviet heavy-armour tank candidates."""
from pathlib import Path
import sys,json,mmap,re
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from launcher_lib.utils.basereader import MixReader
from launcher_lib.utils.formats.vxl import parse_vxl
from launcher_lib.utils.formats.hva import parse_hva
from launcher_lib.utils.render.vxl_render import VxlRenderer
from PIL import Image,ImageDraw
OUT=ROOT/'extracted_mix'
units=[('HTNK','htnk'),('APOC','mtnk'),('IS2','is2')]
needed={stem+suffix+ext for _,stem in units for suffix in ('','tur','barl') for ext in ('.vxl','.hva')}
needed.update(['unittem.pal','voxels.vpl','art.ini'])
found={}
def extract(reader,source):
 for name in sorted(needed-found.keys()):
  e=reader.hash_map.get(reader.filename_to_key(name))
  if e:
   data=bytes(reader.read(e));(OUT/name).write_bytes(data);found[name]={'source':source,'bytes':len(data)};print(name,source,len(data),flush=True)
archives=sorted(ROOT.glob('expandmd*.mix'),reverse=True)+[ROOT/'ra2md.mix',ROOT/'ra2.mix']
for path in archives:
 if not path.exists() or path.stat().st_size<16:continue
 with path.open('rb') as f:
  mm=mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ);reader=MixReader(mm);extract(reader,path.name)
  for nested in ('localmd.mix','local.mix','cachemd.mix','cache.mix','conquermd.mix','conquer.mix','genericmd.mix','generic.mix'):
   e=reader.hash_map.get(reader.filename_to_key(nested))
   if e:
    sub=MixReader(memoryview(mm)[e.offset:e.offset+e.size]);extract(sub,path.name+'/'+nested);del sub
  del reader;mm.close()
(OUT/'soviet_heavy_tanks_sources.json').write_text(json.dumps(found,indent=2),encoding='utf-8')
for unit,stem in units:
 for suffix in ('','tur'):
  for ext in ('.vxl','.hva'):assert stem+suffix+ext in found,(unit,stem+suffix+ext)
 body=parse_vxl((OUT/(stem+'.vxl')).read_bytes());hva=parse_hva((OUT/(stem+'.hva')).read_bytes());extras=[]
 for suffix in ('tur','barl'):
  name=stem+suffix
  if name+'.vxl' in found:
   v=parse_vxl((OUT/(name+'.vxl')).read_bytes());h=parse_hva((OUT/(name+'.hva')).read_bytes()) if name+'.hva' in found else None
   assert v is not None;extras.append((v,h))
 for angle in (0,90,180,270):
  im=VxlRenderer.render_vxl(body,hva_result=hva,extra_vxls=extras,rotation_deg=angle,remap_color='red',pal_path=str(OUT/'unittem.pal') if 'unittem.pal' in found else None,vpl_path=str(OUT/'voxels.vpl') if 'voxels.vpl' in found else None)
  assert im is not None and im.getchannel('A').getbbox();im.save(OUT/f'{stem}_{angle}.png')
  if angle==0:
   bg=Image.new('RGB',(max(180,im.width+30),max(140,im.height+45)),'#20252b');bg.paste(im,((bg.width-im.width)//2,12),im);ImageDraw.Draw(bg).text((12,bg.height-24),f'{unit} / {stem.upper()}',fill='white');bg.save(OUT/f'{stem}.png')
 print('RENDERED',unit,'parts',1+len(extras),flush=True)
sheet=Image.new('RGB',(660,500),'#20252b');d=ImageDraw.Draw(sheet)
for col,(unit,stem) in enumerate(units):
 d.text((col*220+12,10),f'{unit} - Armor=heavy',fill='white')
 for row,angle in enumerate((0,90,180,270)):
  im=Image.open(OUT/f'{stem}_{angle}.png');sheet.paste(im,(col*220+(220-im.width)//2,45+row*110),im);d.text((col*220+12,125+row*110),f'{angle} deg',fill='#cccccc')
sheet.save(OUT/'soviet_heavy_tanks_comparison.png')
print('DONE',flush=True)
