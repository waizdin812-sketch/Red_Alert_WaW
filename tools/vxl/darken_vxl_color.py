"""Darken a VXL's actual indexed color palette while preserving its voxel data."""
from __future__ import annotations

from collections import Counter
from pathlib import Path
import hashlib
import json
import math
import shutil
import struct
import sys

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from launcher_lib.utils.formats.vxl import parse_vxl
from launcher_lib.utils.formats.hva import parse_hva
from launcher_lib.utils.formats.palette import load_pal
from launcher_lib.utils.render.vxl_render import VxlRenderer

SOURCE = Path(r"D:\wenjian\moxing\qt5\Red_Alert_WaW\extracted_mix\北欧三坦克法线重置\aawt.vxl")
FACTOR = 0.65
ANGLES = (0, 45, 90, 135, 180, 225, 270, 315)


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def voxel_map(parsed):
    return {
        (li, x, y, v['z']): (v['color'], v['normal'])
        for li, limb in enumerate(parsed['limbs'])
        for (x, y), col in limb['voxels'].items()
        for v in col
    }


def locate_color_offsets(raw: bytes):
    """Return byte offsets of color indices in original span data records."""
    limbs = parse_vxl(raw)
    if limbs is None:
        raise ValueError('Input VXL failed to parse')
    num_limbs = limbs['num_limbs']
    body_offset = 34 + 768 + num_limbs * 28
    tailer_start = len(raw) - num_limbs * 92
    offsets = []
    for i in range(num_limbs):
        t = tailer_start + i * 92
        ss = body_offset + struct.unpack_from('<I', raw, t)[0]
        se = body_offset + struct.unpack_from('<I', raw, t + 4)[0]
        sd = body_offset + struct.unpack_from('<I', raw, t + 8)[0]
        xs, ys = raw[t + 88], raw[t + 89]
        for j in range(xs * ys):
            start = struct.unpack_from('<i', raw, ss + 4 * j)[0]
            end = struct.unpack_from('<i', raw, se + 4 * j)[0]
            if start < 0:
                continue
            pos, stop = sd + start, sd + end
            while pos <= stop:
                skip, nvox = raw[pos], raw[pos + 1]
                pos += 2 + skip * 0
                offsets.extend(range(pos, pos + 2 * nvox, 2))
                pos += 2 * nvox + 1
    return limbs, offsets


def main():
    if not SOURCE.is_file():
        raise FileNotFoundError(SOURCE)
    source_raw = SOURCE.read_bytes()
    parsed, color_offsets = locate_color_offsets(source_raw)
    active_indices = sorted({source_raw[o] for o in color_offsets if source_raw[o] != 0})
    if not active_indices:
        raise ValueError('No visible color indices found')

    # Palette is the VXL's 768-byte RGB palette. Quantize RGB values to the
    # nearest existing palette entry so the model remains a valid indexed VXL.
    pal_file = SOURCE.parent / 'official_reference' / 'unittem.pal'
    flat = load_pal(str(pal_file))
    palette = [tuple(flat[i:i+3]) for i in range(0, 768, 3)]
    assert len(set(palette)) > 32, 'Invalid external palette'
    nearest = {}
    for idx in active_indices:
        target = tuple(round(c * FACTOR) for c in palette[idx])
        # Preserve faction-color semantics; ordinary colors must never enter remap.
        candidates = list(range(16, 32)) if 16 <= idx < 32 else list(range(32, 240))
        candidates = [j for j in candidates if sum(palette[j]) <= sum(palette[idx])]
        if not candidates:
            candidates = [idx]
        nearest[idx] = min(candidates, key=lambda j: sum((palette[j][k] - target[k]) ** 2 for k in range(3)))

    out_raw = bytearray(source_raw)
    for offset in color_offsets:
        if out_raw[offset]:
            out_raw[offset] = nearest[out_raw[offset]]
    out_raw = bytes(out_raw)
    checked = parse_vxl(out_raw)
    if checked is None:
        raise AssertionError('Darkened VXL does not parse')
    before_voxels, after_voxels = voxel_map(parsed), voxel_map(checked)
    if before_voxels.keys() != after_voxels.keys():
        raise AssertionError('Voxel coordinates changed')
    if any(before_voxels[p][1] != after_voxels[p][1] for p in before_voxels):
        raise AssertionError('Voxel normals changed')
    if any(after_voxels[p][0] != nearest[before_voxels[p][0]] for p in before_voxels):
        raise AssertionError('Unexpected color index change')

    out_dir = ROOT / 'output' / 'aawt_darker_fixed'
    backup_dir = out_dir / 'original_backup'
    image_dir = out_dir / 'eight_directions'
    backup_dir.mkdir(parents=True, exist_ok=True)
    image_dir.mkdir(parents=True, exist_ok=True)
    out_vxl = out_dir / 'aawt.vxl'
    out_vxl.write_bytes(out_raw)
    source_hva = SOURCE.with_suffix('.hva')
    out_hva = out_dir / 'aawt.hva'
    if source_hva.exists():
        shutil.copy2(source_hva, out_hva)
        hva = parse_hva(source_hva.read_bytes())
    else:
        hva = None
    (backup_dir / SOURCE.name).write_bytes(source_raw)

    ref = SOURCE.parent / 'official_reference'
    pal = ref / 'unittem.pal'
    vpl = ref / 'voxels.vpl'
    pair_rows = []
    colors_before, colors_after = Counter(), Counter()
    for limb in parsed['limbs']:
        for col in limb['voxels'].values():
            colors_before.update(v['color'] for v in col if v['color'])
    for limb in checked['limbs']:
        for col in limb['voxels'].values():
            colors_after.update(v['color'] for v in col if v['color'])

    cell_w, cell_h = 680, 360
    sheet = Image.new('RGB', (cell_w * 2, cell_h * 4), '#24272c')
    draw = ImageDraw.Draw(sheet)
    for i, angle in enumerate(ANGLES):
        # This file stores 256-entry RA2 normals as type 4. The renderer's
        # back-face culling path currently treats only type 2 specially, so
        # render a shallow copy marked 0 to use the RA2 normal table normally.
        before_render = dict(parsed)
        before_render['limbs'] = [dict(limb) for limb in parsed['limbs']]
        after_render = dict(checked)
        after_render['limbs'] = [dict(limb) for limb in checked['limbs']]
        for limb in before_render['limbs'] + after_render['limbs']:
            if limb['norm_type'] == 4:
                limb['norm_type'] = 0
        before_img = VxlRenderer.render_vxl(before_render, hva_result=hva, rotation_deg=angle,
                                             pal_path=str(pal), vpl_path=str(vpl),
                                             canvas_size=320, crop=False)
        after_img = VxlRenderer.render_vxl(after_render, hva_result=hva, rotation_deg=angle,
                                            pal_path=str(pal), vpl_path=str(vpl),
                                            canvas_size=320, crop=False)
        if before_img is None or after_img is None:
            raise RuntimeError(f'Render failed at {angle} degrees')
        for label, im in (('before', before_img), ('after', after_img)):
            im.save(image_dir / f'aawt_{angle:03d}_{label}.png')
        # Side-by-side cells make the color difference directly comparable.
        col, row = i % 2, i // 2
        left = before_img
        right = after_img
        x0, y0 = col * cell_w, row * cell_h
        sheet.paste(left, (x0 + 8, y0 + 32), left)
        sheet.paste(right, (x0 + 344, y0 + 32), right)
        draw.text((x0 + 8, y0 + 8), f'{angle:03d} deg  BEFORE', fill='white')
        draw.text((x0 + 344, y0 + 8), f'{angle:03d} deg  AFTER', fill='white')
    comparison = out_dir / 'aawt_before_after.png'
    sheet.save(comparison)

    report = {
        'input': str(SOURCE.resolve()),
        'input_sha256': sha(source_raw),
        'output_vxl': str(out_vxl.resolve()),
        'output_sha256': sha(out_raw),
        'hva_copied': str(out_hva.resolve()) if source_hva.exists() else None,
        'method': 'multiply actual unittem.pal RGB by 0.65; nearest non-brighter palette color, preserving remap category (16-31), ordinary candidates 32-239',
        'darkening_factor': FACTOR,
        'palette_index_mapping': {str(k): v for k, v in nearest.items()},
        'voxel_count': len(before_voxels),
        'changed_voxel_count': sum(before_voxels[p][0] != after_voxels[p][0] for p in before_voxels),
        'geometry_preserved': before_voxels.keys() == after_voxels.keys(),
        'normal_indices_preserved': all(before_voxels[p][1] == after_voxels[p][1] for p in before_voxels),
        'angles_degrees': list(ANGLES),
        'comparison_image': str(comparison.resolve()),
        'eight_direction_images_dir': str(image_dir.resolve()),
        'render_palette': str(pal.resolve()),
        'render_vpl': str(vpl.resolve()),
        'warnings': ['Supersedes incorrect aawt_darker output, which used an all-zero embedded palette and collapsed all colors to remap index 24.', 'Indexed palette quantization means actual darkening varies by source color.'],
        'embedded_palette_unique_colors': len(set(parsed['palette'])),
        'output_unique_voxel_colors': len(colors_after),
        'normal_type_preserved': [l['norm_type'] for l in checked['limbs']],
        'non_remap_to_remap_count': sum(n for idx,n in colors_before.items() if not 16 <= idx < 32 and 16 <= nearest[idx] < 32),
    }
    report_path = out_dir / 'report.json'
    report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps({'output_vxl': str(out_vxl.resolve()), 'comparison': str(comparison.resolve()),
                      'eight_directions': str(image_dir.resolve()), 'report': str(report_path.resolve()),
                      'voxel_count': len(before_voxels), 'changed': report['changed_voxel_count']}, ensure_ascii=False))


if __name__ == '__main__':
    main()
