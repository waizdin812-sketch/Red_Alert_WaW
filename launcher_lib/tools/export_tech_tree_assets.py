#!/usr/bin/env python3
"""Export every country's technology-tree artwork using launcher renderers."""
import argparse
import json
import os
import re
import sys
from collections import Counter
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')


def safe_name(value):
    return re.sub(r'[<>:"/\\|?*\x00-\x1f]', '_', str(value)).strip(' .') or '未命名'


def render_shp_frame(sheet, index, palette):
    """Render one real SHP frame, preserving transparency and cropping padding."""
    from PIL import Image
    frame = sheet['frames'][index]
    if not frame or not frame['width'] or not frame['height']:
        return None
    image = Image.frombytes('P', (frame['width'], frame['height']), bytes(frame['pixels']))
    image.putpalette(palette)
    alpha = Image.frombytes('L', image.size, bytes(255 if value else 0 for value in frame['pixels']))
    image = image.convert('RGBA')
    image.putalpha(alpha)
    bounds = alpha.getbbox()
    return image.crop(bounds) if bounds else None


def export(root, output, reuse_manifest=False):
    from PyQt5.QtWidgets import QApplication
    from launcher_lib.ui.tech_tree_viewer import build_tree, display_name, COLS
    from launcher_lib.ui.waw_database import WAWDatabaseWindow
    from launcher_lib.core.helpers import set_context
    from launcher_lib.utils.formats.ini import parse_ini
    from launcher_lib.utils.formats.csf import parse_csf
    from launcher_lib.utils.formats.palette import load_vpl_from_bytes
    from zizouqi.assets import AssetStore

    app = QApplication.instance() or QApplication([])
    store = AssetStore(root, load_rules=False)
    # These native theater archives are not in AssetStore's default list.
    for source, reader in list(store.archives):
        for nested in ('temperat.mix', 'isotemmd.mix'):
            child = reader.findmix(nested)
            if child is not None:
                store._mount(child, source + '/' + nested, 1)
    rules = parse_ini(store.required('rulesmd.ini'))
    art = parse_ini(store.required('artmd.ini'))
    csf = parse_csf(store.required('ra2md.csf'))
    countries = [c for c in rules['countries'].values() if c not in ('neutral', 'special')]
    palette_names = ('cameo.pal', 'unittem.pal', 'voxels.vpl')
    missing = [name for name in palette_names if store.read(name) is None]
    context = SimpleNamespace(rulesmd_value=rules, artmd_value=art, csf_value=csf,
        _icon_cache={}, _model_cache={}, mix95=None, mix_cameo=None, mix_cameomd=None,
        mix_sequence_list=[reader for _, reader in store.archives],
        unittem_pal=None, voxels_vpl=None)
    # Resolve resources in the same priority order for both native and nested MIX.
    class Readers:
        def findshp(self, name):
            for reader in context.mix_sequence_list:
                if reader.filename_to_key(name) in reader.hash_map:
                    return reader.findshp(name)
            return None
    context.mix95 = Readers()
    raw = store.read('cameo.pal')
    if raw:
        set_context(cameo_pal=[(v & 63) << 2 for v in raw])
    raw = store.read('unittem.pal')
    if raw:
        context.unittem_pal = [(v & 63) << 2 for v in raw]
    raw = store.read('voxels.vpl')
    if raw:
        context.voxels_vpl = load_vpl_from_bytes(raw)
    output.mkdir(parents=True, exist_ok=True)
    previous = {}
    manifest_path = output / 'manifest.json'
    if reuse_manifest and manifest_path.exists():
        previous_report = json.loads(manifest_path.read_text(encoding='utf-8'))
        if (previous_report.get('missing_base_resources') == missing
                and previous_report.get('version') == (root/'version.txt').read_text().strip()
                and previous_report.get('game_root') == str(root)):
            previous = {(e['country'], e['id']): e for e in previous_report['entries']}
    report = {'game_root': str(root), 'version': (root/'version.txt').read_text().strip(),
              'missing_base_resources': missing, 'countries': [], 'entries': []}
    for country in countries:
        country_name = display_name(country, rules.get(country, {}), csf)
        tree = build_tree(rules, country, csf)
        entries = [(COLS[col][0].replace('/', '与'), uid, name, info)
                   for columns in tree.values() for col, units in enumerate(columns)
                   for uid, name, info in units]
        counts = Counter((category, safe_name(name)) for category, _, name, _ in entries)
        report['countries'].append({'id': country, 'name': country_name, 'entries': len(entries)})
        for category, uid, name, info in entries:
            stem = safe_name(name)
            if counts[category, stem] > 1:
                stem += ' [' + uid + ']'
            directory = output / safe_name(country_name) / category
            for folder in ('图标', '模型', '八方向图'):
                (directory / folder).mkdir(parents=True, exist_ok=True)
            entry = dict(country=country, country_name=country_name, category=category,
                         id=uid, name=name, files={}, missing=[])
            old_entry = previous.get((country, uid))
            if old_entry and (category not in ('建筑', '防御塔') or 'model' in old_entry['files']):
                if all((output / rel).is_file() for rel in old_entry['files'].values()):
                    report['entries'].append(old_entry)
                    continue
            icon = WAWDatabaseWindow._get_unit_icon(context, uid) if 'cameo.pal' not in missing else None
            if icon is not None and not icon.isNull():
                path = directory/'图标'/f'{stem}.png'
                if not icon.save(str(path), 'PNG'): raise IOError(path)
                entry['files']['icon'] = str(path.relative_to(output))
            else:
                entry['missing'].append('图标：缺少调色板或 SHP')
            image = info.get('image', uid)
            is_infantry = uid in rules.get('infantrytypes', {}).values()
            # The database also tries VXL for aircraft and voxel-based defenses.
            kind = 'infantrytypes' if is_infantry else 'vehicletypes'
            model = None
            palette_available = context.unittem_pal is not None
            if not is_infantry and not palette_available:
                for reader in context.mix_sequence_list:
                    if reader.filename_to_key(image + '.vxl') in reader.hash_map:
                        voxel = reader.findvxl(image + '.vxl')
                        palette_available = bool(voxel and any(any(rgb) for rgb in voxel.get('palette', [])))
                        if palette_available:
                            entry['palette'] = 'VXL embedded palette; external VPL unavailable'
                        break
            if palette_available:
                model = WAWDatabaseWindow._get_unit_model(context, uid, kind)
            if model is not None and not model.isNull():
                path = directory/'八方向图'/f'{stem}.png'
                if not model.save(str(path), 'PNG'): raise IOError(path)
                entry['files']['directions'] = str(path.relative_to(output))
                # Export a real occupied cell from the database's 3x3 sheet.
                cell = model.copy(0, 0, model.width()//3, model.height()//3)
                path = directory/'模型'/f'{stem}.png'
                if not cell.save(str(path), 'PNG'): raise IOError(path)
                entry['files']['model'] = str(path.relative_to(output))
            else:
                static = None
                if category in ('建筑', '防御塔') and context.unittem_pal:
                    definition = art.get(image, {})
                    base = definition.get('image', image)
                    candidates = [base]
                    if definition.get('newtheater') in ('yes', 'true', '1') and len(base) > 1:
                        candidates.insert(0, base[0] + 't' + base[2:])
                        candidates.append(base[0] + 'g' + base[2:])
                    if definition.get('theater') in ('yes', 'true', '1'):
                        candidates.insert(0, base + '.tem')
                    for candidate in candidates:
                        filename = candidate if candidate.endswith('.tem') else candidate + '.shp'
                        raw_shp = store.read(filename)
                        if raw_shp is None:
                            continue
                        from launcher_lib.utils.formats.shp import parse_shp_newformat
                        sheet = parse_shp_newformat(raw_shp)
                        if sheet and sheet['frames']:
                            static = render_shp_frame(sheet, 0, context.unittem_pal)
                            if static is not None:
                                entry['model_source'] = filename
                                break
                    if static is not None:
                        path = directory/'模型'/f'{stem}.png'
                        static.save(path)
                        entry['files']['model'] = str(path.relative_to(output))
                        entry['missing'].append('八方向图：固定朝向 SHP 建筑，仅保存真实静态视角')
                if static is None:
                    entry['missing'].append('模型/八方向图：缺少基础资源或模型')
            report['entries'].append(entry)
        print(country_name, len(entries), flush=True)
    report['summary'] = dict(countries=len(countries), entries=len(report['entries']),
        icons=sum('icon' in e['files'] for e in report['entries']),
        direction_sheets=sum('directions' in e['files'] for e in report['entries']))
    (output/'manifest.json').write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps(report['summary'], ensure_ascii=False))
    return report


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--game-root', type=Path, default=ROOT)
    parser.add_argument('--output', type=Path, default=ROOT/'zizouqi'/'sucai')
    parser.add_argument('--reuse-manifest', action='store_true', help='Reuse artwork from an existing manifest with the same palette availability')
    args = parser.parse_args()
    export(args.game_root.resolve(), args.output.resolve(), args.reuse_manifest)
