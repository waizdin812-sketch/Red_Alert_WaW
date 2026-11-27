"""Extract theater-specific terrain-object art and map placements for the FPS."""
import json
from pathlib import Path

from PIL import Image
from fps.export_buildings import THEATERS
from fps.export_sprites import archives
from fps.map_sources import discover_maps
from launcher_lib.utils.formats.ini import parse_ini
from launcher_lib.utils.formats.shp import parse_shp_newformat
from zizouqi.assets import NESTED


def export(root):
    data = root / "fps/godot/data"
    out = data / "scenery"
    out.mkdir(exist_ok=True)
    nested = set(NESTED)
    for base in ("temperat", "snow", "urban", "urbann", "desert", "lunar"):
        nested.update((base + ".mix", base + "md.mix"))
    readers = archives(root, sorted(nested))

    def read(name):
        for reader in readers:
            entry = reader.hash_map.get(reader.filename_to_key(name))
            if entry:
                return bytes(reader.read(entry))
        return None

    maps = {}
    assets = {}
    for source in discover_maps(root).values():
        scene = parse_ini(source.read_bytes())
        suffix = THEATERS[scene["map"]["theater"]][1]
        objects = {}
        for packed, code in scene.get("terrain", {}).items():
            if not packed.isdigit() or not code:
                continue
            key = code + "-" + suffix
            if key not in assets:
                raw = read(code + "." + suffix) or read(code + ".shp")
                palette_suffix = suffix
                # Some temperate/snow maps place tree IDs supplied only with New Urban art.
                if not raw and code.startswith("tree") and suffix in ("tem", "sno"):
                    raw = read(code + ".ubn")
                    palette_suffix = "ubn"
                sheet = parse_shp_newformat(raw) if raw else None
                frame = sheet["frames"][0] if sheet and sheet["frames"] else None
                assets[key] = False
                if frame:
                    picture = Image.frombytes("P", (frame["width"], frame["height"]), frame["pixels"])
                    picture.putpalette(bytes((v & 63)*4 for v in read("iso" + palette_suffix + ".pal")[:768]))
                    picture.info["transparency"] = 0
                    rgba = picture.convert("RGBA")
                    bounds = rgba.getbbox()
                    if bounds:
                        rgba.crop(bounds).save(out / (key + ".png"))
                        assets[key] = True
            if assets[key]:
                objects.setdefault(key, []).append(int(packed))
        if objects:
            maps[source.name] = objects
    (data / "scenery.txt").write_text(json.dumps(maps, separators=(",", ":")))
    print(len(maps), "maps,", sum(assets.values()), "of", len(assets), "art variants")


if __name__ == "__main__":
    export(Path(__file__).resolve().parents[1])
