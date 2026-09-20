"""Original coast and route construction using verified TEMPERATE tile records."""
import json
import math
import sys
from collections import Counter, defaultdict
from map_format import ROOT, TILE, cells, encode_tiles, write_ini, read_ini, unpack5

CATALOG = ROOT / '.temp/south_cross/assets/temperate_tiles.json'


class Terrain:
    def __init__(self, width=96, height=112):
        self.width, self.height = width, height
        self.catalog = {t['id']: t for t in json.loads(CATALOG.read_text(encoding='utf-8-sig'))}
        self.tiles = {p: (0, 0, 0, 0) for p in cells(width, height)}
        self.reserved = set()

    def stamp(self, tile, x, y, level=0):
        record = self.catalog[tile]
        for sub in record['subtiles']:
            dx = (2 * sub['y'] + sub['x']) // 60
            dy = (2 * sub['y'] - sub['x']) // 60
            p = x + dx, y + dy
            if p not in self.tiles:
                raise ValueError(f'Tile {tile} outside map at {p}')
            self.tiles[p] = tile, sub['sub'], level, 0

    def route(self, points, radius=2, tile=418):
        for a, b in zip(points, points[1:]):
            steps = max(abs(b[0] - a[0]), abs(b[1] - a[1]))
            for i in range(steps + 1):
                x = round(a[0] + (b[0] - a[0]) * i / max(1, steps))
                y = round(a[1] + (b[1] - a[1]) * i / max(1, steps))
                for dx in range(-radius, radius + 1):
                    for dy in range(-radius, radius + 1):
                        p = x + dx, y + dy
                        if p in self.tiles:
                            self.tiles[p] = tile, 0, 0, 0
                            self.reserved.add(p)

    def section(self):
        return {'Theater': 'TEMPERATE', 'Size': f'0,0,{self.width},{self.height}',
                'LocalSize': f'4,6,{self.width - 8},{self.height - 12}'}

    def build(self):
        for (x, y) in self.tiles:
            if x < 48 or y < 48 or x > 148 or y > 166:
                self.tiles[x, y] = 322, 0, 0, 0
            elif min(x - 48, y - 48, 148 - x, 166 - y) < 4:
                self.tiles[x, y] = 418, 0, 0, 0
            elif math.sin(x / 9) + math.cos(y / 7) + math.sin((x + y) / 13) > 0.9:
                self.tiles[x, y] = 131, 0, 0, 0
        for x in range(49, 148):
            for y, tile in ((47, 92), (166, 108)):
                if (x, y) in self.tiles and (x, y + 1) in self.tiles:
                    self.stamp(tile, x, y)
        for y in range(49, 166):
            for x, tile in ((47, 100), (148, 116)):
                if (x, y) in self.tiles and (x + 1, y) in self.tiles:
                    self.stamp(tile, x, y)
        self.route([(76, 79), (82, 96), (97, 108), (109, 130), (133, 147)])
        self.route([(76, 79), (97, 83), (114, 104), (128, 119), (133, 147)])
        self.route([(82, 96), (65, 108), (72, 129), (98, 148), (133, 147)], radius=1)
        self.route([(97, 108), (114, 104)])
        self.route([(109, 130), (128, 119)])
        # Closed two-level northern plateau. Orientation checked against local
        # height differences in three reference maps; no terrain copied.
        a, b, c, d = 64, 86, 65, 88
        for x in range(a + 1, b):
            for y in range(c + 1, d):
                old = self.tiles[x, y]
                self.tiles[x, y] = old[0], old[1], 1, 0
        for y in range(c + 1, d):
            self.stamp(29, a, y, 0)
            self.stamp(31, b, y, 0)
        for x in range(a + 1, b):
            self.stamp(30, x, c, 0)
            self.stamp(32, x, d, 0)
        for tile, x, y, level in ((33,a,c,0), (34,b,c,0), (35,b,d,0), (36,a,d,0)):
            self.stamp(tile, x, y, level)
        return self


def atlas():
    terrain = Terrain(64, 64)
    ids = list(range(89, 121)) + list(range(29, 49))
    labels = {}
    for i, tile in enumerate(ids):
        x, y = 40 + (i % 8) * 7, 40 + (i // 8) * 7
        terrain.stamp(tile, x, y)
        labels[str(i)] = y * 1000 + x
    output = ROOT / '.temp/south_cross/terrain_atlas.map'
    write_ini(output, {'Map': terrain.section(), 'Basic': {'Name': 'Terrain atlas', 'NewINIFormat': 4},
                       'IsoMapPack5': encode_tiles(terrain.tiles), 'Waypoints': labels})
    print(output)


if __name__ == '__main__':
    if '--slopes' in sys.argv:
        counts = defaultdict(Counter)
        for name in ('c1a01md.map', 'all09t.map', 'sov07tmd.map'):
            raw = unpack5(read_ini(ROOT / 'maps' / name)['IsoMapPack5'])
            records = {(r[0], r[1]): r[2:] for r in TILE.iter_unpack(raw[:len(raw) // 11 * 11])}
            for (x, y), t in records.items():
                if 29 <= t[0] <= 48:
                    counts[t[0]].update([tuple(records.get((x + dx, y + dy), (-1, 0, -99, 0))[2] - t[2]
                        for dx, dy in ((-1, 0), (0, -1), (1, 0), (0, 1)))])
        for tile, count in sorted(counts.items()):
            print(tile, count.most_common(3))
        for p,t in records.items():
            if t[0] == 33 and tuple(records.get((p[0]+dx,p[1]+dy),(-1,0,-99,0))[2]-t[2]
                    for dx,dy in ((-1,0),(0,-1),(1,0),(0,1))) == (-1,-1,0,0):
                print('corner sample',p)
                for dy in range(-2,3):
                    print([records.get((p[0]+dx,p[1]+dy)) for dx in range(-2,3)])
                break
    else:
        atlas()
