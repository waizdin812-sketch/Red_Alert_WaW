"""Unproject Westwood TMP tile diamonds into square patches for FPS floor meshes."""
from collections import defaultdict, Counter
from functools import lru_cache
import gzip
import json
import math
from pathlib import Path
from fps.map_sources import compiled_maps
import struct

import numpy as np
from PIL import Image
from fps.export_sprites import archives
from fps.export_buildings import THEATERS
from fps.terrain import CELL
from launcher_lib.utils.formats.ini import parse_ini
from zizouqi.assets import NESTED

STEMS = dict(temperate='temperat',snow='snow',urban='urban',newurban='urbann',
             lunar='lunar',desert='desert')


def export(root):
    data = root/'fps/godot/data'
    needed = defaultdict(Counter)
    for path in compiled_maps(data):
        with gzip.open(path) as stream:
            meta = json.loads(stream.read(struct.unpack('<I',stream.read(4))[0]))
            needed[meta['map']['theater']].update((i,s) for _,_,i,s,_,_ in CELL.iter_unpack(stream.read()))
    nested = set(NESTED) | {"isotemmd.mix", "isosnomd.mix", "sno.mix", "urb.mix"}
    for stem in [*STEMS.values(),'isotemp','isosnow','isourb','isoubn','isolun','isodes']:
        nested.update((stem+'.mix',stem+'md.mix'))
    readers = archives(root,sorted(nested))
    @lru_cache(maxsize=48)
    def read(name):
        for reader in readers:
            e = reader.hash_map.get(reader.filename_to_key(name))
            if e:
                return bytes(reader.read(e))
        return b''

    out = data/'terrain'
    out.mkdir(exist_ok=True)
    coords = (np.arange(32)+0.5)/32
    x,y = np.meshgrid(coords,coords)
    row = ((x+y)*15).astype(int).clip(0,28)
    widths = np.array([4*i+4 if i<15 else 4*(29-i) for i in range(30)])
    column = ((x-y)*30+30).astype(int)-(60-widths[row])//2
    samples = np.r_[0,widths.cumsum()][row]+np.clip(column,0,widths[row]-1)
    for theater, counts in needed.items():
        stem = STEMS[theater]
        cfg = parse_ini(read(stem+'md.ini') or read(stem+'.ini'))
        ext = THEATERS[theater][1]
        pal = np.frombuffer(read('iso'+ext+'.pal'),dtype=np.uint8).reshape(-1,3)*4
        names = []
        for key in sorted(k for k in cfg if k.startswith('tileset') and k[7:].isdigit()):
            section = cfg[key]
            if not section.get('tilesinset','').isdigit():
                continue
            names.extend(f"{section['filename']}{i:02}.{ext}" for i in range(1,int(section['tilesinset'])+1))
        side = math.ceil(math.sqrt(len(counts)+1))
        atlas = Image.new('RGB',(side*32,side*32),(82,97,65))
        lookup = {}
        terrain_types = [None]
        ramp_types = [0]
        covered = 0
        for (index,sub), count in sorted(counts.items()):
            if index==-1 or index==65535:
                index=0
            if not 0<=index<len(names):
                continue
            raw=read(names[index])
            if len(raw)<16: continue
            w,h,bw,bh=struct.unpack_from('<4I',raw)
            if (bw,bh)!=(60,30) or sub>=w*h: continue
            offset=struct.unpack_from('<I',raw,16+4*sub)[0]
            if not offset or offset+952>len(raw): continue
            pixels=np.frombuffer(raw,dtype=np.uint8,count=900,offset=offset+52)
            key=f'{index}/{sub}'
            if key not in lookup:
                slot=len(lookup)+1
                lookup[key]=slot
                terrain_types.append(raw[offset+41])
                ramp_types.append(raw[offset+42])
                atlas.paste(Image.fromarray(pal[pixels[samples]]),((slot%side)*32,(slot//side)*32))
            covered+=count
        atlas.save(out/(theater+'.png'))
        (data/(theater+'-tiles.txt')).write_text(json.dumps(dict(side=side,tiles=lookup,terrain_types=terrain_types,ramp_types=ramp_types),separators=(',',':')))
        print(theater,covered,'/',sum(counts.values()),len(lookup),'tiles',flush=True)


if __name__=='__main__':
    export(Path(__file__).resolve().parents[1])
