"""Convert map-placed VXL body and turret parts into compact Godot instances."""
import gzip
import json
from pathlib import Path
from fps.map_sources import compiled_maps
import struct

import numpy as np
from fps.export_sprites import archives
from launcher_lib.utils.formats.vxl import parse_vxl


def write_distant_model(path):
    with gzip.open(path, 'rb') as stream:
        fine_width, = struct.unpack('<f', stream.read(4))
        points = list(struct.iter_unpack('<hhhBBB', stream.read()))
    width = max(round(8192 / 12), round(fine_width * 8192))
    groups = {}
    for x, y, z, red, green, blue in points:
        key = (x // width, y // width, z // width)
        values = groups.setdefault(key, [0] * 7)
        for index, value in enumerate((x, y, z, red, green, blue, 1)):
            values[index] += value
    with gzip.GzipFile(str(path.with_suffix('.distant.bin')), 'wb', mtime=0) as stream:
        stream.write(struct.pack('<f', width / 8192))
        for *sums, count in groups.values():
            stream.write(struct.pack('<hhhBBB', *(round(value / count) for value in sums)))


def export(root):
    readers = archives(root)

    def read(name):
        for reader in readers:
            entry = reader.hash_map.get(reader.filename_to_key(name))
            if entry:
                return bytes(reader.read(entry))
        return None

    data = root / 'fps/godot/data'
    images = set()
    for path in compiled_maps(data):
        with gzip.open(path) as stream:
            header = json.loads(stream.read(struct.unpack('<I', stream.read(4))[0]))
        members = (member for team in header['teams'].values() for member in team['members'])
        for unit in (*header['placements'], *members):
            if unit['category'] in ('units', 'aircraft'):
                images.add(header['types'][unit['unit_type']].get('image', unit['unit_type']))
    palette = np.frombuffer(read('unittem.pal'), np.uint8).reshape(-1, 3) * 4
    out = data/'vehicles'
    out.mkdir(exist_ok=True)
    count = 0
    for name in sorted(images):
        points = []
        for suffix in ('', 'tur', 'barl'):
            raw = read(name + suffix + '.vxl')
            if not raw:
                continue
            for limb in parse_vxl(raw)['limbs']:
                base = np.array(limb['min_bounds'])
                step = (limb['max_bounds']-base)/np.maximum(1,[limb[k+'_size'] for k in 'xyz'])
                for (x,y), column in limb['voxels'].items():
                    for voxel in column:
                        px,py,pz = base + step*([x+.5,y+.5,voxel['z']+.5])
                        points.append((py,pz,-px,*palette[voxel['color']]))
        if not points:
            continue
        cloud = np.array(points)
        xyz = cloud[:,:3]
        extent = np.ptp(xyz,axis=0)
        xyz -= xyz.min(axis=0)+extent*[0.5,0,0.5]
        xyz /= max(extent.max(),1)
        with gzip.GzipFile(str(out/(name+'.bin')), 'wb', mtime=0) as dst:
            dst.write(struct.pack('<f',1/max(extent.max(),1)))
            for x,y,z,r,g,b in cloud:
                dst.write(struct.pack('<hhhBBB',round(x*8192),round(y*8192),round(z*8192),int(r),int(g),int(b)))
        write_distant_model(out / (name + ".bin"))
        count += 1
    print(f'{count}/{len(images)} placed vehicle images')


if __name__ == '__main__':
    export(Path(__file__).resolve().parents[1])
