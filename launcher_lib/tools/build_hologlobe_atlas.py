"""Build the offline ID texture from Natural Earth's public-domain 1:50m Admin 0 GeoJSON.

Source: https://github.com/nvkelso/natural-earth-vector/blob/master/geojson/ne_50m_admin_0_countries.geojson
Usage: python tools/build_hologlobe_atlas.py ne_50m_admin_0_countries.geojson
Rows follow PathConfig.country_mapping IDs. These are fictional campaign territories.
"""

import gzip
import math
import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw

TERRITORIES = [
    "USA PRI VIR",
    "JPN KOR TWN PHL FSM MHL MNP GUM PLW KIR NRU",
    "FRA MCO TGO SLE SEN NGA NER MRT MLI LBR GNB GIN GHA GMB CIV CPV BFA BEN TCD CMR",
    "DEU CHE NLD LUX LIE BEL",
    "GBR IRL JEY GGY IMN BMU FLK GIB",
    "SDN EGY ERI DJI SOM SOL ETH YEM",
    "IRQ IRN SYR SAU QAT OMN LBN KWT JOR ISR PSX BHR ARE",
    "VEN PER ECU COL BOL PAN NIC MEX HND GTM SLV CRI BLZ CUB AIA CYM VGB TCA MSR TTO VCT LCA KNA ABW CUW JAM HTI GRD MAF BLM DOM DMA BRB BHS ATG SXM",
    "RUS",
    "LBY DZA TUN MAR SAH",
    "AFG PAK",
    "ATA SGS ATF HMD",
    "AUS NZL NFK ATC PNG NCL FJI VUT SLB ASM PCN TON WSM NIU COK WLF PYF TUV TLS",
    "ZWE ZMB UGA TZA SDS SYC RWA MOZ MUS MWI MDG KEN COM BDI SWZ ZAF NAM LSO BWA STP GAB GNQ COD COG CAF AGO SHN",
    "CAN GRL SPM",
    "AUT HUN SVK CZE SVN",
    "SWE NOR ISL ALD FIN FRO DNK",
    "BRA GUY SUR",
    "IND LKA NPL MDV BTN BGD KAS IOT IOA",
    "ITA SMR MLT VAT GRC CYP",
    "POL LTU LVA EST",
    "BLR MDA",
    "SRB MNE MKD KOS HRV BIH ALB ROU BGR",
    "UKR",
    "UZB TKM TJK KGZ KAZ",
    "GEO AZE ARM",
    "CHN MNG PRK MAC HKG",
    "ESP PRT AND",
    "URY PRY CHL ARG",
    "THA SGP MYS LAO IDN KHM MMR BRN VNM",
    "TUR CYN",
]


def _clip_ring(points, axis, limit, sign):
    """Clip a closed lon/lat ring against one side of a geographic tile."""
    result = []
    previous = points[-1]
    for current in points:
        a, b = (previous[axis] - limit) * sign, (current[axis] - limit) * sign
        if (a < 0) != (b < 0):
            t = a / (a - b)
            result.append(tuple(x + t * (y - x) for x, y in zip(previous, current)))
        if b >= 0:
            result.append(current)
        previous = current
    return result


def build_vectors(shapes, destination):
    # Tile edges are used only for area fills. The linework retains the source
    # vertices, so artificial tile seams never appear as political boundaries.
    tiles = {}

    def cell(x, y):
        return tiles.setdefault(f"{x},{y}", [[], []])

    def tile_index(value, offset):
        return max(0, min(offset // 5 - 1, math.floor((value + offset) / 10)))

    def fixed(points):
        return [[round(x * 10000), round(y * 10000)] for x, y in points]

    edges = {}
    for _, owner, poly in sorted(shapes, reverse=True):
        xs, ys = zip(*poly[0])
        for tx in range(tile_index(min(xs), 180), tile_index(max(xs), 180) + 1):
            for ty in range(tile_index(min(ys), 90), tile_index(max(ys), 90) + 1):
                left, bottom = tx * 10 - 180, ty * 10 - 90
                rings = []
                for ring in poly:
                    clipped = ring
                    for axis, limit, sign in (
                        (0, left, 1),
                        (0, left + 10, -1),
                        (1, bottom, 1),
                        (1, bottom + 10, -1),
                    ):
                        if not clipped:
                            break
                        clipped = _clip_ring(clipped, axis, limit, sign)
                    if len(clipped) >= 3:
                        # Subdivide long clipping edges for accurate projection
                        # of tile parallels on the sphere.
                        dense = []
                        for a, b in zip(clipped, clipped[1:] + clipped[:1]):
                            steps = max(
                                1, math.ceil(max(abs(a[0] - b[0]), abs(a[1] - b[1])))
                            )
                            dense.extend(
                                (
                                    a[0] + (b[0] - a[0]) * k / steps,
                                    a[1] + (b[1] - a[1]) * k / steps,
                                )
                                for k in range(steps)
                            )
                        rings.append(fixed(dense))
                if rings:
                    cell(tx, ty)[0].append([owner, rings])
        for ring in poly:
            points = fixed(ring)
            for a, b in zip(points, points[1:]):
                edge = tuple(sorted((tuple(a), tuple(b))))
                if edge[0] != edge[1]:
                    edges.setdefault(edge, []).append(owner)

    # Join consecutive equal-style segments to use round joins in the view.
    groups = {}
    for (a, b), owners in edges.items():
        x, y = (a[0] + b[0]) / 20000, (a[1] + b[1]) / 20000
        if abs(x) == 180 or abs(y) == 90:
            continue
        key = (
            tile_index(x, 180),
            tile_index(y, 90),
            owners[0],
            owners[-1] if len(owners) > 1 else 0,
        )
        groups.setdefault(key, []).append((a, b))
    for (tx, ty, a, b), segments in groups.items():
        lines = cell(tx, ty)[1]
        adjacency = {}
        for x, y in segments:
            adjacency.setdefault(x, set()).add(y)
            adjacency.setdefault(y, set()).add(x)
        while adjacency:
            start = next(iter(adjacency))
            points = [start]
            for _ in range(2):
                while points[-1] in adjacency:
                    x = points[-1]
                    y = next(iter(adjacency[x]))
                    for u, v in ((x, y), (y, x)):
                        adjacency[u].remove(v)
                        if not adjacency[u]:
                            del adjacency[u]
                    points.append(y)
                points.reverse()
            lines.append([a, b, points])
    data = json.dumps(tiles, separators=(",", ":")).encode()
    destination.write_bytes(gzip.compress(data, mtime=0))


def build(source):
    width, height = 4096, 2048
    atlas = Image.new("L", (width, height))
    draw = ImageDraw.Draw(atlas)
    owners = {}
    for idx, group in enumerate(TERRITORIES, 1):
        for country in group.split():
            assert country not in owners
            owners[country] = idx
    features = json.loads(Path(source).read_text())["features"]
    # Draw large polygons first so enclaves and small islands survive rasterization.
    shapes = []
    for feature in features:
        geom = feature["geometry"]
        polys = (
            geom["coordinates"]
            if geom["type"] == "MultiPolygon"
            else [geom["coordinates"]]
        )
        owner = owners[feature["properties"]["ADM0_A3"]]
        for poly in polys:
            ring = poly[0]
            area = abs(sum(a * d - b * c for (a, b), (c, d) in zip(ring, ring[1:])))
            shapes.append((area, owner, poly))
    build_vectors(
        shapes,
        Path(__file__).resolve().parents[1]
        / "launcher_lib/ui/hologlobe_vectors.json.gz",
    )
    for _, owner, poly in sorted(shapes, reverse=True):
        for i, ring in enumerate(poly):
            points = [
                ((x + 180) * width / 360, (90 - y) * height / 180) for x, y in ring
            ]
            draw.polygon(points, fill=owner if i == 0 else 0)
            if i == 0:
                draw.line(points, fill=owner + 32, width=1)
    assert all(atlas.histogram()[i] for i in range(1, 32))
    atlas.save(
        Path(__file__).resolve().parents[1] / "launcher_lib/ui/hologlobe.png",
        optimize=True,
    )


if __name__ == "__main__":
    build(sys.argv[1])
