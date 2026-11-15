"""Upgrade only the verified experimental EXE; preserve MIX and rollback."""
import json,hashlib,sys,datetime
from pathlib import Path
import psutil
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from tools.ai_cover_experiment.install import patch_exe
root=Path(__file__).resolve().parents[2];manifest=root/'ai-cover-experiment.json'
info=json.loads(manifest.read_text());exe=root/'gamemd.exe'
if any(p.info['exe'] and Path(p.info['exe']).resolve()==exe for p in psutil.process_iter(['exe'])):raise RuntimeError('Close the project game first')
if hashlib.sha256(exe.read_bytes()).hexdigest()!=info['exe_sha256']:raise RuntimeError('Executable changed; refusing overwrite')
if hashlib.sha256((root/'expandmd99.mix').read_bytes()).hexdigest()!=info['mix_sha256']:raise RuntimeError('MIX changed; inspect first')
backup=root/'.temp/ai-path-audit'/('before-regroup-'+datetime.datetime.now().strftime('%Y%m%d-%H%M%S'));backup.mkdir()
(backup/'gamemd.exe').write_bytes(exe.read_bytes());(backup/'manifest.json').write_bytes(manifest.read_bytes())
data,newinfo=patch_exe((Path(info['backup'])/'gamemd.exe').read_bytes(),Path(__file__).with_name('cover.dll').read_bytes())
temp=root/'gamemd.exe.regroup.tmp';temp.write_bytes(data);temp.replace(exe)
assert exe.read_bytes()==data
info.update(newinfo);info['exe_sha256']=hashlib.sha256(data).hexdigest();info['version']='regroup-v1';info['previous_version_backup']=str(backup)
manifest.write_text(json.dumps(info,indent=2));print(json.dumps(info))
