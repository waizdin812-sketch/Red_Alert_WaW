"""Restore this experiment only if its installed files are unchanged."""
import argparse,hashlib,json
from pathlib import Path
import psutil
ap=argparse.ArgumentParser();ap.add_argument('target',type=Path);args=ap.parse_args()
target=args.target.resolve();info=json.loads((target/'ai-cover-experiment.json').read_text())
backup=Path(info['backup']);assert backup.parent==target
if any(p.info['exe'] and Path(p.info['exe']).resolve()==target/'gamemd.exe' for p in psutil.process_iter(['exe'])):raise RuntimeError('Close the game first')
for name,key in [('gamemd.exe','exe_sha256'),('expandmd99.mix','mix_sha256')]:
    if hashlib.sha256((target/name).read_bytes()).hexdigest()!=info[key]:raise RuntimeError(name+' changed after installation; refusing to overwrite')
    assert (backup/name).is_file()
for name in ['gamemd.exe','expandmd99.mix']:
    temp=target/(name+'.restore.tmp');temp.write_bytes((backup/name).read_bytes());temp.replace(target/name)
(target/'ai-cover-experiment.json').rename(target/'ai-cover-experiment.restored.json')
print('Restored executable and MIX; unrelated settings preserved')
