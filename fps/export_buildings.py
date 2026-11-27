"""Resolve placed structures to theater SHPs and palette-indexed standing art."""
from functools import lru_cache
import gzip
import json
from pathlib import Path
from fps.map_sources import compiled_maps
import struct

from PIL import Image
from fps.export_sprites import archives
from launcher_lib.utils.formats.shp import parse_shp_newformat
from launcher_lib.utils.formats.ini import parse_ini
from zizouqi.assets import NESTED

THEATERS = {'temperate': ('t','tem'), 'snow': ('a','sno'), 'urban': ('u','urb'),
            'newurban': ('n','ubn'), 'desert': ('d','des'), 'lunar': ('l','lun')}


def export(root):
    nested = set(NESTED)
    for theater in ('temperat','snow','urban','urbann','desert','lunar','isourb',
                    'isoubn','isodes','isolun','isosnow','isosno','isotem'):
        nested.update((theater+'.mix', theater+'md.mix'))
    readers = archives(root, sorted(nested))
    def read(name):
        for reader in readers:
            entry = reader.hash_map.get(reader.filename_to_key(name))
            if entry:
                return bytes(reader.read(entry))
        return None

    data = root/'fps/godot/data'
    out = data/'structures'
    out.mkdir(exist_ok=True)
    art = parse_ini(read('artmd.ini'))

    @lru_cache(None)
    def convert(name, pal):
        raw = read(name+'.shp')
        if not raw or len(raw)<32:
            return None
        # The SHP uses absolute pixel offsets. Keep those intact and decode frame zero.
        sheet = parse_shp_newformat(raw[:6]+b'\x01\x00'+raw[8:])
        f = sheet['frames'][0] if sheet else None
        if not f:
            return None
        palette = read(pal+'.pal')
        if not palette or len(palette)<768:
            return None
        im = Image.frombytes('P',(f['width'],f['height']),f['pixels'])
        im.putpalette(bytes((v & 63)*4 for v in palette[:768]))
        im.info['transparency'] = 0
        im = im.convert('RGBA')
        bounds = im.getbbox()
        if not bounds:
            return None
        key = name+'-'+pal
        im.crop(bounds).save(out/(key+'.png'))
        return key

    mapping = {}
    footprints = {}
    for path in sorted(compiled_maps(data)):
        with gzip.open(path) as stream:
            scene = json.loads(stream.read(struct.unpack('<I',stream.read(4))[0]))
        theater = scene['map']['theater']
        code, suffix = THEATERS[theater]
        for unit in scene['placements']:
            if unit['category'] != 'structures':
                continue
            uid = unit['unit_type']
            name = scene['types'][uid].get('image',uid)
            lookup = theater+'/'+name
            if lookup in mapping:
                continue
            section = art.get(name,{})
            foundation = section.get('foundation', '').split('x')
            if len(foundation) == 2 and all(v.isdigit() and int(v)>0 for v in foundation):
                footprints[name] = list(map(int, foundation))
            pal = 'iso'+suffix if section.get('terrainpalette')=='yes' else 'unit'+suffix
            prefix = section.get('palette', '')
            if prefix and read(prefix+suffix+'.pal'):
                pal = prefix+suffix
            names = [name]
            if section.get('newtheater')=='yes':
                names = [name[:1]+c+name[2:] for c in (code,'g')]+names
            mapping[lookup] = ''
            for candidate in dict.fromkeys(names):
                asset = convert(candidate,pal) or convert(candidate,'unittem')
                if asset:
                    mapping[lookup] = asset
                    break
    (data/'foundations.txt').write_text(json.dumps(footprints,separators=(',',':')))
    (data/'buildings.txt').write_text(json.dumps(mapping,separators=(',',':')))
    print(sum(bool(v) for v in mapping.values()),'of',len(mapping),'theater/image pairs')


if __name__ == '__main__':
    export(Path(__file__).resolve().parents[1])
