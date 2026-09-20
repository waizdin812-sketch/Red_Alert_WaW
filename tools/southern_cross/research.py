"""Read-only source analysis; write derived research files under this directory."""
from pathlib import Path
import configparser
import json
import sys
import zipfile
import xml.etree.ElementTree as ET
import hashlib
import re

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from launcher_lib.utils.basereader import MixReader


def main():
    out = ROOT / '.temp/south_cross/source_audit'
    out.mkdir(parents=True, exist_ok=True)
    # The user explicitly selected the original, not the separately revised novel.
    doc = ROOT / 'xiaoshuo/历史战役小说：南十字星.docx'
    with zipfile.ZipFile(doc) as z:
        root = ET.fromstring(z.read('word/document.xml'))
    ns = {'w': 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'}
    paragraphs = [''.join(t.text or '' for t in p.findall('.//w:t', ns))
                  for p in root.findall('.//w:p', ns)]
    (out / 'novel.txt').write_text('\n'.join(f'{i:04}: {p}' for i, p in enumerate(paragraphs)), encoding='utf-8')
    chapters = [{'paragraph': i, 'title': p.strip()} for i, p in enumerate(paragraphs)
                if re.fullmatch(r'第[一二三四五六七八九十百0-9]+章.*', p.strip())]
    manifest = {'source': str(doc.relative_to(ROOT)),
                'sha256': hashlib.sha256(doc.read_bytes()).hexdigest(),
                'paragraphs': len(paragraphs), 'chapters': chapters}
    (out / 'source.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding='utf-8')
    mix = MixReader((ROOT / 'expandmd99.mix').read_bytes())
    for name in ('rulesmd.ini', 'temperatmd.ini', 'temperat.ini'):
        data = mix.extract_raw(name)
        if data:
            (out / name).write_bytes(data)
    survey = {}
    for path in sorted((ROOT / 'maps').iterdir()):
        if path.suffix.lower() not in ('.map', '.yrm'):
            continue
        ini = configparser.ConfigParser(interpolation=None, strict=False)
        ini.optionxform = str
        # FA2 accepts empty-key lines that Python's ConfigParser rejects.
        source = path.read_bytes().decode('latin1')
        source = '\n'.join(line for line in source.splitlines()
                           if not line.lstrip().startswith('='))
        ini.read_string(source)
        survey[path.name] = {
            'map': dict(ini['Map']) if 'Map' in ini else {},
            'basic': dict(ini['Basic']) if 'Basic' in ini else {},
            'counts': {s: len(ini[s]) for s in ('Terrain', 'Structures', 'Units', 'Infantry',
                       'Triggers', 'Events', 'Actions', 'TeamTypes', 'TaskForces',
                       'ScriptTypes', 'AITriggerTypes', 'CellTags', 'Waypoints') if s in ini},
        }
    (out / 'map_survey.json').write_text(json.dumps(survey, indent=2, ensure_ascii=False), encoding='utf-8')
    print(f'Extracted {len(paragraphs)} novel paragraphs; surveyed {len(survey)} maps.')
    print(json.dumps(manifest, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
