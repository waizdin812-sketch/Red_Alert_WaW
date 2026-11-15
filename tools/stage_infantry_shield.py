import hashlib,json,re,shutil,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from zizouqi.assets import AssetStore
from launcher_lib.core.patch import infantry_shield
clone=Path(json.loads((ROOT/'.temp/infantry-deploy/staged.json').read_text())['clone'])
assert clone!=ROOT and clone.name.startswith('waw-animation-damage-test-')
import psutil
assert not any(p.info['exe'] and Path(p.info['exe']).parent==clone for p in psutil.process_iter(['exe']))
backup=ROOT/'.temp/infantry-shield/fixture-backup'
backup.mkdir(parents=True,exist_ok=True)
manifest={}
for name in ['gamemd.exe','rulesmd.ini','artmd.ini','WAWSHLD.shp']:
 p=clone/name;manifest[name]=p.exists()
 if p.exists() and not (backup/name).exists():shutil.copy2(p,backup/name)
if not (backup/'manifest.json').exists():(backup/'manifest.json').write_text(json.dumps(manifest))
shutil.copy2(ROOT/'gamemd.exe',clone/'gamemd.exe')
result=infantry_shield.apply(clone/'gamemd.exe')
assert result['success'],result
store=AssetStore(ROOT,load_rules=False)
text=store.required('rulesmd.ini').decode('latin1')
start=text.lower().index('[animations]')+len('[animations]')
text=text[:start]+chr(10)+'987654=WAWSHLD'+chr(10)+text[start:]
(clone/'rulesmd.ini').write_bytes(text.encode('latin1'))
assets=ROOT/'launcher_lib/core/patch/infantry_shield_assets'
(clone/'artmd.ini').write_bytes(store.required('artmd.ini')+bytes([13,10])+(assets/'art.ini').read_bytes())
shutil.copy2(assets/'WAWSHLD.shp',clone/'WAWSHLD.shp')
(ROOT/'.temp/infantry-shield/staged.json').write_text(json.dumps({'clone':str(clone),'result':result,'sha256':hashlib.sha256((clone/'gamemd.exe').read_bytes()).hexdigest()},indent=2))
print(result)

