"""Pack original infantry selection cameos in one Godot texture."""
import io
import json
from pathlib import Path
from PIL import Image
from fps.export_sprites import archives
from launcher_lib.utils.formats.ini import parse_ini
from zizouqi.shp import ShpImage, load_palette


def export(root):
    readers = archives(root)
    def read(name):
        for reader in readers:
            entry = reader.hash_map.get(reader.filename_to_key(name))
            if entry:
                return bytes(reader.read(entry))
        return None

    art = parse_ini(read('artmd.ini'))
    rules = parse_ini(read('rulesmd.ini'))
    palette = load_palette(read('cameo.pal'))
    portraits, by_image = {}, {}
    for unit in rules['infantrytypes'].values():
        image = rules.get(unit, {}).get('image', unit)
        cameo = art.get(image, {}).get('cameo','')
        if not cameo:
            continue
        if cameo not in portraits:
            if cameo.endswith(('.pcx','.png')):
                raw = read(cameo)
                if not raw:
                    continue
                portrait = Image.open(io.BytesIO(raw)).convert('RGB')
            else:
                raw = read(cameo+'.shp')
                if not raw:
                    continue
                shp = ShpImage(raw)
                portrait = Image.frombytes('P',(shp.width,shp.height),shp.frame(0))
                portrait.putpalette(palette)
            portraits[cameo] = portrait.convert('RGB')
        by_image[image] = cameo
    offsets = {}
    atlas = Image.new('RGB',(16*60,48*((len(portraits)+15)//16)))
    for i,(cameo,portrait) in enumerate(portraits.items()):
        offsets[cameo] = i
        atlas.paste(portrait.resize((60,48),Image.Resampling.LANCZOS),((i%16)*60,(i//16)*48))
    out = root/'fps/godot/data'
    atlas.save(out/'portraits.png')
    (out/'portraits.txt').write_text(json.dumps({k:offsets[v] for k,v in by_image.items()}))
    heroes = (out/'heroes.txt').read_text().splitlines()
    countries = {rules[k]['requiredhouses'] for k in heroes if rules[k].get('image',k) in by_image}
    print(len(portraits),'portraits,',len(countries),'hero countries')


if __name__=='__main__':
    export(Path(__file__).resolve().parents[1])
