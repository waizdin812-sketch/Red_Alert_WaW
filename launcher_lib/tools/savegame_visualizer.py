"""Offline YR 1.001-family save snapshot explorer; never runs game code.

Usage: python -m tools.savegame_visualizer SAVE054B.SAV --root . --output output/save-view
Requires Pillow, olefile and liblzo2 (or python-lzo). Resource readers reuse launcher code.
"""
from __future__ import annotations
import argparse
import configparser
import ctypes
import ctypes.util
import hashlib
import html
import json
import mmap
from pathlib import Path
import re
import struct


def decode_contents(data, limit=512*1024*1024):
    """0x4A2B60: eight-byte header, then LZO1X block (max 64 KiB).

    Header's second word is buffer length, including on the short final block;
    actual produced length comes from the decompressor, not that header word.
    """
    try:
        import lzo
        decompress=lambda chunk:lzo.decompress(chunk,False,65536)
    except ImportError:
        name=ctypes.util.find_library('lzo2')
        if not name:raise RuntimeError('Install python-lzo or system liblzo2')
        lib=ctypes.CDLL(name)
        fn=lib.lzo1x_decompress_safe
        fn.argtypes=[ctypes.c_void_p,ctypes.c_size_t,ctypes.c_void_p,ctypes.POINTER(ctypes.c_size_t),ctypes.c_void_p]
        fn.restype=ctypes.c_int
        def decompress(chunk):
            out=ctypes.create_string_buffer(65536);length=ctypes.c_size_t(65536)
            if fn(chunk,len(chunk),out,ctypes.byref(length),None)!=0:
                raise ValueError('Invalid LZO block')
            return out.raw[:length.value]
    pos=0;result=bytearray()
    while pos<len(data):
        if len(data)-pos<8:raise ValueError('truncated block header')
        size,capacity=struct.unpack_from('<II',data,pos);pos+=8
        if not 0<size<=65536 or not 0<capacity<=65536:raise ValueError('Invalid block lengths')
        if pos+size>len(data):raise ValueError('truncated compressed block')
        block=decompress(data[pos:pos+size]);pos+=size
        if len(block)>capacity:raise ValueError('Block exceeds declared capacity')
        result.extend(block)
        if len(result)>limit:raise ValueError('Decoded save exceeds configured safety limit')
    return bytes(result)


SIGNATURES={
 'cell':(0x7e4eec,0x7e4ed0,0x7e4ec8,0x7e4ec0),
 'building':(0x7e3ebc,0x7e3ea0,0x7e3e98,0x7e3e90),
 'unit':(0x7f5c70,0x7f5c54,0x7f5c4c,0x7f5c44),
 'infantry':(0x7eb058,0x7eb03c,0x7eb034,0x7eb02c),
}
TYPE_SIGNATURES={'building':0x7e4570,'unit':0x7f6218,'infantry':0x7eb610}


def offsets(data,signature):
    return (m.start() for m in re.finditer(re.escape(struct.pack('<'+'I'*len(signature),*signature)),data))


def extract_world(data):
    u32=lambda o:struct.unpack_from('<I',data,o)[0]
    types={}
    for kind,vt in TYPE_SIGNATURES.items():
        for o in offsets(data,(vt,vt-28,vt-36,vt-44)):
            if o<4 or o+0x40>len(data):continue
            name=data[o+0x24:o+0x3d].split(b'\0')[0]
            if re.fullmatch(rb'[A-Za-z0-9_\-]+',name):
                types[u32(o-4)]={'name':name.decode(),'kind':kind,'offset':o}
    cells=[]
    for o in offsets(data,SIGNATURES['cell']):
        if o+0x148>len(data):continue
        x,y=struct.unpack_from('<hh',data,o+0x24)
        tile=struct.unpack_from('<i',data,o+0x38)[0]
        if not (0<=x<=1024 and 0<=y<=1024 and 0<=tile<100000):continue
        cells.append(dict(x=x,y=y,tile=tile,subtile=data[o+0x11a],level=data[o+0x11b],
                          overlay=struct.unpack_from('<i',data,o+0x44)[0],offset=o))
    objects=[];unresolved=0
    for kind in ('building','unit','infantry'):
        typeoff=0x520 if kind=='building' else 0x6c4 if kind=='unit' else 0x6c0
        for o in offsets(data,SIGNATURES[kind]):
            if o+typeoff+4>len(data):continue
            typ=types.get(u32(o+typeoff))
            if not typ:unresolved+=1;continue
            x,y,z=struct.unpack_from('<iii',data,o+0x9c)
            health=struct.unpack_from('<i',data,o+0x6c)[0]
            if not data[o+0x74] or data[o+0x81] or health<=0:continue
            if not (0<=x<262144 and 0<=y<262144):continue
            objects.append(dict(kind=kind,type=typ['name'],id=u32(o+0x10),
                pointer=u32(o-4),owner=u32(o+0x21c),health=health,
                x=x/256,y=y/256,z=z,offset=o))
    return dict(cells=cells,objects=objects,types=list(types.values()),unresolved_objects=unresolved)


class Assets:
    """Use existing encrypted MIX parser; mmap large archives to bound memory."""
    def __init__(self,root):
        from launcher_lib.utils.basereader import MixReader
        self.root=Path(root);self.readers=[];self.handles=[];self.cache={};self.warnings=[]
        names=['ra2.mix','ra2md.mix']+[p.name for p in sorted(self.root.glob('expandmd*.mix'))]
        for name in names:
            p=self.root/name
            if not p.exists() or p.stat().st_size<16:continue
            try:
                f=p.open('rb');mm=mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ)
                self.handles.extend([f,mm]);r=MixReader(mm)
                self.readers.insert(0,(name,r))
                for nested in ['local.mix','localmd.mix','cache.mix','cachemd.mix','isotemp.mix','isosnow.mix',
                    'isotemmd.mix','isosnomd.mix','isogen.mix','isogenmd.mix','neutral.mix','ntrlmd.mix','generic.mix','genermd.mix','snow.mix','snowmd.mix',
                    'temperat.mix','tem.mix','conquer.mix','conqmd.mix','newtem.mix','newurb.mix','urban.mix','urbann.mix']:
                    e=r.hash_map.get(r.filename_to_key(nested))
                    if e:
                        child=MixReader(memoryview(r.data)[e.offset:e.offset+e.size])
                        self.readers.insert(0,(name+'/'+nested,child))
            except (ValueError,struct.error,IndexError) as exc:self.warnings.append(f'{name}: {exc}')
    def get(self,name):
        name=name.lower()
        if name in self.cache:return self.cache[name]
        local=self.root/name
        if local.is_file():value=(local.read_bytes(),str(local))
        else:
            value=(None,None)
            for source,r in self.readers:
                e=r.hash_map.get(r.filename_to_key(name))
                if e:
                    value=(bytes(r.data[e.offset:e.offset+e.size]),source+':'+name);break
        self.cache[name]=value
        return value


def ini(data):
    cfg=configparser.ConfigParser(strict=False,interpolation=None,inline_comment_prefixes=(';',))
    cfg.read_string(data.decode('latin1',errors='replace'));return cfg


def decode_tmp(data,index,palette):
    from PIL import Image
    w,h,bw,bh=struct.unpack_from('<4i',data)
    if not (0<=index<w*h and bw==60 and bh==30):raise ValueError('Unsupported TMP geometry')
    off=struct.unpack_from('<I',data,16+index*4)[0]
    if off<16 or off+52+900>len(data):raise ValueError('Missing TMP subtile')
    tx,ty,extra_offset,z_offset,extra_z,ex,ey,ew,eh,flags=struct.unpack_from('<9iI',data,off)
    palette_rgb=bytes(min(255,c*4) for c in palette)
    pixels=data[off+52:off+52+900];diamond=Image.new('RGBA',(60,30));p=0
    for y in range(30):
        width=4*y+4 if y<15 else 4*(29-y)
        left=(60-width)//2
        for x in range(width):
            c=pixels[p];p+=1
            diamond.putpixel((left+x,y),tuple(palette_rgb[c*3:c*3+3])+(255,))
    dx,dy=ex-tx,ey-ty
    if flags&1 and 0<ew<=2048 and 0<eh<=2048:
        start=off+52+900+(900 if flags&2 else 0)
        if start+ew*eh>len(data):raise ValueError('Truncated TMP extra image')
        left,top=min(0,dx),min(0,dy)
        image=Image.new('RGBA',(max(60,dx+ew)-left,max(30,dy+eh)-top))
        image.paste(diamond,(-left,-top),diamond)
        extra=Image.frombytes('P',(ew,eh),data[start:start+ew*eh])
        extra.putpalette(palette_rgb);extra.info['transparency']=0
        extra=extra.convert('RGBA');image.paste(extra,(dx-left,dy-top),extra)
        image.info['origin']=(left,top)
        return image
    diamond.info['origin']=(0,0)
    return diamond


def saved_theater(data):
    # ScenarioClass stores Theater immediately before its FileName[0x104].
    # Restrict to early Scenario image; later type IDs also contain map-like strings.
    matches=list(re.finditer(rb'[A-Za-z0-9_\\/ .-]{1,240}\.(?:MAP|map|YRM|yrm|MPR|mpr)\x00',data[:65536]))
    for match in matches:
        if match.start()>=4:
            value=struct.unpack_from('<I',data,match.start()-4)[0]
            if value in (0,1):return ('temperate','snow')[value]
    raise ValueError('Saved theater not identified; specify --theater explicitly')


def tile_names(assets,theater):
    names=[]
    raw,_=assets.get({'temperate':'temperatmd.ini','snow':'snowmd.ini'}[theater])
    if raw is None:raw,_=assets.get('temperat.ini' if theater=='temperate' else 'snow.ini')
    cfg=ini(raw)
    for section in cfg.sections():
        if not re.fullmatch(r'TileSet\d+',section,re.I):continue
        base=cfg.get(section,'FileName',fallback='')
        count=cfg.getint(section,'TilesInSet',fallback=0)
        for n in range(1,count+1):names.append(f'{base}{n:02d}'+('.tem' if theater=='temperate' else '.sno'))
    return names


def voxel_sprite(assets,name,palette):
    from launcher_lib.utils.formats.vxl import parse_vxl
    from launcher_lib.utils.formats.hva import parse_hva
    from launcher_lib.utils.render.vxl_render import VxlRenderer
    raw,source=assets.get(name+'.vxl')
    if raw is None:return None
    model=parse_vxl(raw)
    if model is None:return None
    hva,_=assets.get(name+'.hva')
    extras=[]
    for suffix in ('tur','barl'):
        part,_=assets.get(name+suffix+'.vxl');transform,_=assets.get(name+suffix+'.hva')
        if part:
            parsed=parse_vxl(part)
            if parsed:extras.append((parsed,parse_hva(transform) if transform else None))
    # Static pose only: exact saved hull/turret facing remains a separate decoder task.
    return VxlRenderer.render_vxl(model,canvas_size=128,
        hva_result=parse_hva(hva) if hva else None,extra_vxls=extras or None,
        external_palette=[tuple(c*4 for c in palette[i:i+3]) for i in range(0,768,3)])


def render(world,assets,output,theater='temperate',scale=0.5):
    from PIL import Image,ImageDraw
    from launcher_lib.utils.formats.shp import parse_shp_newformat
    output_scale=scale
    scale=1.0  # Composite opaque terrain neighbours before resampling transparent edges.
    cells=world['cells']
    if not cells:raise ValueError('No validated map cells: unsupported save layout')
    names=tile_names(assets,theater);suffix='tem' if theater=='temperate' else 'sno'
    palette,_=assets.get('iso'+suffix+'.pal');unitpal,_=assets.get('unit'+suffix+'.pal')
    if palette is None or unitpal is None:raise ValueError('Missing theater palettes')
    projected=lambda x,y,z=0:((x-y)*30,(x+y)*15-z*15/104)
    points=[projected(c['x'],c['y'],c['level']*104) for c in cells]
    minx=min(p[0] for p in points)-180;miny=min(p[1] for p in points)-220
    width=int((max(p[0] for p in points)-minx+180)*scale)
    height=int((max(p[1] for p in points)-miny+180)*scale)
    canvas=Image.new('RGB',(width,height),(22,25,29));draw=ImageDraw.Draw(canvas)
    pos=lambda x,y,z=0:tuple(round((v-m)*scale) for v,m in zip(projected(x,y,z),(minx,miny)))
    tilecache={};stats={'terrain_rendered':0,'terrain_missing':0,'sprites_rendered':0,'object_markers':0,'voxel_rendered':0};sources={}
    for c in sorted(cells,key=lambda c:(c['x']+c['y'],c['x'])):
        key=(c['tile'],c['subtile'])
        if key not in tilecache:
            image=None
            if c['tile']<len(names):
                raw,src=assets.get(names[c['tile']])
                if raw:
                    try:image=decode_tmp(raw,c['subtile'],palette);sources[names[c['tile']]]=src
                    except (ValueError,struct.error,IndexError):pass
            tilecache[key]=(image.resize((max(1,round(image.width*scale)),max(1,round(image.height*scale)))),
                            tuple(round(v*scale) for v in image.info['origin'])) if image else None
        x,y=pos(c['x'],c['y'],c['level']*104);image=tilecache[key]
        if image:
            image,(dx,dy)=image
            canvas.paste(image,(x+dx,y+dy),image);stats['terrain_rendered']+=1
        else:
            draw.polygon([(x+30*scale,y),(x+60*scale,y+15*scale),(x+30*scale,y+30*scale),(x,y+15*scale)],fill=(65,55,70))
            stats['terrain_missing']+=1
    artbytes,artsource=assets.get('artmd.ini')
    if artbytes is None and (assets.root/'extracted_mix/artmd.ini').is_file():
        artsource=str(assets.root/'extracted_mix/artmd.ini');artbytes=Path(artsource).read_bytes()
        assets.warnings.append('Using extracted art cache; may differ from save-time definitions')
    art=ini(artbytes) if artbytes else configparser.ConfigParser()
    if artsource:sources['artmd.ini']=artsource
    spritecache={};voxeltypes=set()
    rulesbytes,rulessource=assets.get('rulesmd.ini')
    if rulesbytes is None and (assets.root/'extracted_mix/rulesmd.ini').is_file():
        rulessource=str(assets.root/'extracted_mix/rulesmd.ini');rulesbytes=Path(rulessource).read_bytes()
        assets.warnings.append('Using extracted rules cache; may differ from save-time definitions')
    rules=ini(rulesbytes) if rulesbytes else configparser.ConfigParser()
    if rulessource:sources['rulesmd.ini']=rulessource
    for obj in sorted(world['objects'],key=lambda o:o['x']+o['y']):
        typ=obj['type'];key=(typ,obj['kind'])
        if key not in spritecache:
            image=None;name=rules.get(typ,'Image',fallback=typ).lower()
            section=next((v for v in art.sections() if v.lower()==name),name)
            name=art.get(section,'Image',fallback=name).lower()
            candidates=[name+'.shp']
            if obj['kind']=='building' and len(name)>1:
                candidates=[name[0]+t+name[2:]+'.shp' for t in (('t','a') if theater=='temperate' else ('a','t'))]+candidates
            for candidate in candidates:
                raw,source=assets.get(candidate)
                if not raw:continue
                try:
                    shp=parse_shp_newformat(raw)
                    if not shp:continue
                    frame=next((f for f in shp['frames'][:8] if f),None)
                    if frame is None:continue
                    image=Image.new('RGBA',(shp['canvas_width'],shp['canvas_height']))
                    piece=Image.frombytes('P',(frame['width'],frame['height']),frame['pixels'])
                    piece.putpalette(bytes(min(255,c*4) for c in unitpal));piece.info['transparency']=0
                    image.paste(piece.convert('RGBA'),(frame['x'],frame['y']))
                    image=image.resize((max(1,round(image.width*scale)),max(1,round(image.height*scale))))
                    sources[candidate]=source;break
                except (ValueError,IndexError,struct.error):image=None
            if image is None and obj['kind']=='unit':
                try:
                    image=voxel_sprite(assets,name,unitpal)
                    if image:
                        image=image.resize((max(1,round(image.width*scale)),max(1,round(image.height*scale))))
                        voxeltypes.add(key)
                except (ValueError,IndexError,KeyError,TypeError,struct.error) as exc:
                    assets.warnings.append(f'Voxel {name}: {exc}')
            spritecache[key]=image
        image=spritecache[key];x,y=pos(obj['x'],obj['y'],obj['z'])
        if image:
            canvas.paste(image,(x-image.width//2,y-image.height//2),image);stats['sprites_rendered']+=1
            if key in voxeltypes:stats['voxel_rendered']+=1
        else:
            color={'unit':'#64c9ff','infantry':'#f4df73','building':'#e38987'}[obj['kind']]
            draw.ellipse((x-3,y-3,x+3,y+3),fill=color);stats['object_markers']+=1
    if output_scale!=1:
        canvas=canvas.resize((max(1,round(canvas.width*output_scale)),
                              max(1,round(canvas.height*output_scale))),Image.Resampling.LANCZOS)
    canvas.save(output/'snapshot.png')
    return stats,sources


def main():
    import olefile
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('save',type=Path);parser.add_argument('--root',type=Path,default=Path('.'))
    parser.add_argument('--output',type=Path,default=Path('output/save-view'))
    parser.add_argument('--theater',choices=['auto','temperate','snow'],default='auto')
    parser.add_argument('--scale',type=float,default=.5)
    args=parser.parse_args()
    if not .1<=args.scale<=1:parser.error('--scale must be 0.1..1')
    args.output.mkdir(parents=True,exist_ok=True)
    with olefile.OleFileIO(args.save) as save:
        raw=save.openstream('CONTENTS').read();data=decode_contents(raw)
        metadata={p[0]:save.openstream(p).read().decode('utf-16-le',errors='replace').rstrip('\0')
                  for p in save.listdir() if p[0] in ('Scenario Description','Player House','Executable Name')}
    world=extract_world(data)
    if args.theater=='auto':args.theater=saved_theater(data)
    assets=Assets(args.root);stats,sources=render(world,assets,args.output,args.theater,args.scale)
    report=dict(save=str(args.save.resolve()),sha256=hashlib.sha256(args.save.read_bytes()).hexdigest(),
        decoded_bytes=len(data),metadata=metadata,theater=args.theater,stats=stats,asset_sources=sources,
        warnings=assets.warnings,limitations=['Experimental 32-bit YR layout profile; not universal save support',
        'Static terrain and first available SHP pose; no game simulation',
        'Static vehicle voxel pose; exact saved facing not reconstructed; missing resources use markers',
        'No overlay sprites, fog, lighting, building animations or exact depth sorting',
        'Owner pointer retained for inspection; faction colours not reconstructed'])
    (args.output/'world.json').write_text(json.dumps(world,ensure_ascii=False),encoding='utf-8')
    (args.output/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    title=html.escape(metadata.get('Scenario Description',args.save.name))
    page='''<!doctype html><meta charset="utf-8"><title>Save snapshot</title>
<style>body{background:#15181e;color:#ddd;font:15px sans-serif}#view{overflow:auto;height:80vh}img{transform-origin:0 0}pre{white-space:pre-wrap}</style>
<h1>'''+title+'''</h1><p>Offline static reconstruction · mouse wheel zoom · drag scrollbars to pan. Missing sprites appear as coloured markers.</p>
<div id="view"><img id="map" src="snapshot.png"></div><pre>'''+html.escape(json.dumps(report['stats'],indent=2))+'''</pre>
<script>let z=1;document.querySelector('#view').onwheel=e=>{e.preventDefault();z=Math.max(.2,Math.min(5,z*(e.deltaY<0?1.15:1/1.15)));document.querySelector('#map').style.width=(z*'''+str(__import__('PIL.Image',fromlist=['Image']).open(args.output/'snapshot.png').width)+''')+'px'};</script>'''
    (args.output/'index.html').write_text(page,encoding='utf-8')
    print(json.dumps(dict(output=str(args.output.resolve()),cells=len(world['cells']),objects=len(world['objects']),**stats),ensure_ascii=False))


if __name__=='__main__':main()
