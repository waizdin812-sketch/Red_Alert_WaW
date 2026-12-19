"""Generate the upload manifest for flat character RGB/mask clips."""
import hashlib
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from launcher_lib.core.kbn_catalog import CHARACTERS, UNAVAILABLE_PACKAGES, validate_catalog

LABELS = {'idle_breath': '待机呼吸', 'happy': '开心', 'angry': '生气',
          'sad': '难过', 'talk': '说话', 'dual_pistols': '双枪射击',
          'salute': '敬礼', 'victory_fist': '胜利挥拳', 'observe': '观察',
          'psychic_hand': '精神控制', 'staff_tap': '法杖点地', 'aim': '瞄准',
          'cap_adjust': '整理军帽', 'tactical_scan': '战术观察'}


def build(root):
    output = root / 'kbn_data_1113.json'
    previous = json.loads(output.read_text(encoding='utf-8')) if output.is_file() else {}
    result = {'heros': {}}
    for hero in CHARACTERS:
        if hero in UNAVAILABLE_PACKAGES:
            result['heros'][hero] = {}
            continue
        entries = {}
        for rgb in sorted((root / hero).glob('*_rgb.mp4'),
                          key=lambda p: (not p.name.startswith('idle_breath'), p.name)):
            key = rgb.name[:-8]
            if key not in LABELS:
                continue
            info = {'display_name': LABELS[key], 'locked': False,
                    'trigger': 'idle' if key == 'idle_breath' else None, 'weight': 1}
            old = previous.get('heros', {}).get(hero, {}).get(key, {})
            for field in ('trigger', 'weight', 'locked', 'display_name'):
                if field in old:
                    info[field] = old[field]
            for kind in ('rgb', 'mask'):
                path = root / hero / f'{key}_{kind}.mp4'
                info[f'{kind}_url'] = f'https://gitee.com/ccworld/waw_assets/releases/download/{hero}/{path.name}'
                info[f'{kind}_sha256'] = hashlib.sha256(path.read_bytes()).hexdigest()
            entries[key] = info
        result['heros'][hero] = entries
    validate_catalog(result)
    output = root / 'kbn_data_1113.json'
    output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(output, {hero: len(entries) for hero, entries in result['heros'].items()})
    return result


if __name__ == '__main__':
    build(Path(__file__).resolve().parents[1] / 'image/kbn')
