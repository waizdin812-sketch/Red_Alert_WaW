"""Resolve reports referenced by the packed maps against SOUNDMD and MIX banks."""
import gzip
import json
from pathlib import Path
from fps.map_sources import compiled_maps
from launcher_lib.utils.basereader import MixReader
from launcher_lib.utils.tech_tree_audio import GameAudioLibrary


def export(root):
    data = root/'fps/godot/data'
    sounds = GameAudioLibrary(root)
    art = MixReader((root / "expandmd99.mix").read_bytes()).findini("artmd.ini")
    control = json.loads((data / "control.txt").read_text())
    animations = {name for profile in control["profiles"] for name in profile["impact_animations"].values()}
    impact_reports = {name: art[name]["report"] for name in animations if art.get(name, {}).get("report")}
    names = {report.strip() for reports in impact_reports.values() for report in reports.split(",")}
    for path in compiled_maps(data):
        with gzip.open(path) as stream:
            scene = json.loads(stream.read(int.from_bytes(stream.read(4),'little')))
        for entry in scene['infantry'].values():
            for field in ('deploysound', 'undeploysound'):
                names.update(x.strip() for x in entry['unit'].get(field,'').split(',') if x.strip())
        slots = [entry['slots'] for entry in scene['infantry'].values()]
        for unit in slots + list(scene['armaments'].values()):
            for weapon in unit.values():
                names.update(x.strip() for x in weapon['properties'].get('report','').split(',') if x.strip())
    out = data/'audio'
    out.mkdir(exist_ok=True)
    reports = {}
    for name in sorted(names):
        rule = sounds.sound_rules.get(name,{})
        samples = []
        for raw in rule.get('sounds',name).replace(',',' ').split():
            key = raw.lstrip('$#').removesuffix('.wav')
            if key in sounds:
                (out/(key+'.bin')).write_bytes(sounds.wav_bytes(key))
                samples.append(key)
        if samples:
            reports[name] = dict(samples=samples, volume=float(rule.get('volume',100))/100)
    (data/'impact-reports.txt').write_text(json.dumps(impact_reports,sort_keys=True))
    (data/'reports.txt').write_text(json.dumps(reports,separators=(',',':')))
    print(len(reports),'of',len(names),'reports;',len(list(out.glob('*.bin'))),'samples')


if __name__=='__main__':
    export(Path(__file__).resolve().parents[1])
