"""Pack eight original ready facings per infantry image for Godot billboards."""
from pathlib import Path
import mmap
import json

from PIL import Image
from fps.map_sources import discover_maps
from launcher_lib.utils.basereader import MixReader
from launcher_lib.utils.formats.shp import parse_shp_newformat
from zizouqi.assets import NESTED
from zizouqi.sequence import sequence_frames


def archives(root, nested=NESTED):
    readers = []

    def mount(data, depth):
        reader = MixReader(data)
        readers.append(reader)
        if depth < 2:
            for name in nested:
                entry = reader.hash_map.get(reader.filename_to_key(name))
                if entry:
                    mount(data[entry.offset:entry.offset + entry.size], depth + 1)

    for path in sorted(root.glob('*.mix'), key=lambda p: (p.name.startswith('expandmd'),p.name), reverse=True):
        with path.open('rb') as stream:
            mount(memoryview(mmap.mmap(stream.fileno(), 0, access=mmap.ACCESS_READ)), 0)
    return readers


def export_projectile(read, out, name, art, palette_name="anim.pal", columns=None):
    sheet = parse_shp_newformat(read(art.get(name, {}).get("image", name) + ".shp"))
    palette = bytes((v & 63) << 2 for v in read(palette_name))
    width, height = sheet["canvas_width"], sheet["canvas_height"]
    frames = sheet["frames"][int(art.get(name, {}).get("animlow", 0)):int(art.get(name, {}).get("animhigh", len(sheet["frames"]) - 1)) + 1]
    columns = min(columns or len(frames), len(frames))
    rows = (len(frames) + columns - 1) // columns
    strip = Image.new("RGBA", (width * columns, height * rows))
    for index, frame in enumerate(frames):
        if frame:
            image = Image.frombytes("P", (frame["width"], frame["height"]), frame["pixels"])
            image.putpalette(palette)
            image.info["transparency"] = 0
            strip.paste(image.convert("RGBA"), ((index % columns) * width + frame["x"], (index // columns) * height + frame["y"]))
    strip.save(out / (name + ".png"))
    return len(frames), columns, rows


def export_impacts(read, out, art):
    impacts = {}
    for name in ("anayiexp", "thaexp", "cdkexpl", "demtexp", "virusguard", "warpin"):
        frames, columns, rows = export_projectile(read, out, name, art, columns=8)
        impacts[name] = dict(frames=frames, columns=columns, rows=rows,
                             rate=int(art[name].get("rate", 900)),
                             translucent=art[name].get("translucent") == "yes")
    (out / "impact-sprites.txt").write_text(json.dumps(impacts))


def export_sprites(root):
    readers = archives(root)

    def read(name):
        for reader in readers:
            entry = reader.hash_map.get(reader.filename_to_key(name))
            if entry:
                return bytes(reader.read(entry))
        return None

    from launcher_lib.utils.formats.ini import parse_ini
    rules = parse_ini(read('rulesmd.ini'))
    art = parse_ini(read('artmd.ini'))
    palette = bytes((v & 63) << 2 for v in read('unittem.pal'))
    for name in ("electball", "anayiball", "ltbomb", "virusball"):
        export_projectile(read, root / "fps/godot/data", name, art)
    export_impacts(read, root / "fps/godot/data", art)
    export_projectile(read, root / "fps/godot/data", "bombcurs", art, "mousepal.pal")
    units = rules['infantrytypes'].values()
    images = {rules.get(uid, {}).get('image', uid) for uid in units}
    for source in discover_maps(root).values():
        overrides = parse_ini(source.read_bytes())
        for uid in set(overrides.get("infantrytypes", {}).values()) | (set(overrides) & set(units)):
            image = overrides.get(uid, {}).get("image", rules.get(uid, {}).get("image", uid))
            images.add(image)
    out = root/'fps/godot/data/infantry'
    out.mkdir(exist_ok=True)
    exported = set()
    actions = {}
    for image in sorted(images):
        raw = read(image + '.shp')
        sheet = parse_shp_newformat(raw) if raw else None
        if not sheet:
            continue
        sequence = art.get(art.get(image, {}).get('sequence', ''), {})
        rows = []
        actions[image] = {}
        for action in ('ready', 'walk', 'fireup'):
            value = sequence.get(action, '0,1,1' if action == 'ready' else '')
            indices = [sequence_frames(value, (facing+4)%8, len(sheet['frames'])) for facing in range(8)]
            if not all(indices):
                continue
            if action == 'ready':
                indices = [idx[:1] for idx in indices]
            if any(not sheet['frames'][i] for idx in indices for i in idx):
                continue
            actions[image][action] = [len(rows), len(indices[0])]
            for oriented in zip(*indices):
                row = []
                for i in oriented:
                    frame = sheet['frames'][i]
                    indexed = Image.frombytes('P', (frame['width'], frame['height']), frame['pixels'])
                    indexed.putpalette(palette)
                    indexed.info['transparency'] = 0
                    canvas = Image.new('RGBA', (sheet['canvas_width'], sheet['canvas_height']))
                    canvas.paste(indexed.convert('RGBA'), (frame['x'], frame['y']))
                    row.append(canvas)
                rows.append(row)
        if 'ready' not in actions[image]:
            del actions[image]
            continue
        bounds = [f.getbbox() for row in rows for f in row if f.getbbox()]
        if not bounds:
            continue
        crop = (min(b[0] for b in bounds), min(b[1] for b in bounds),
                max(b[2] for b in bounds), max(b[3] for b in bounds))
        w, h = crop[2]-crop[0], crop[3]-crop[1]
        strip = Image.new('RGBA', (8*w,h*len(rows)))
        for t, row in enumerate(rows):
            for i, face in enumerate(row):
                strip.paste(face.crop(crop), (i*w,t*h))
        strip.save(out/(image+'.png'))
        exported.add(image)
    (out.parent/'infantry-actions.txt').write_text(json.dumps(actions,separators=(',',':')))
    print({a:sum(a in actions[i] for i in exported) for a in ('ready','walk','fireup')})
    print(f'{len(exported)} sheets; {sum(rules.get(u, {}).get("image",u) in exported for u in units)}/{len(units)} infantry entries')


if __name__ == '__main__':
    export_sprites(Path(__file__).resolve().parents[1])
