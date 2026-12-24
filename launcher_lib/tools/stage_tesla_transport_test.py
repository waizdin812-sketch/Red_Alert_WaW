from pathlib import Path
import sys,json,hashlib
sys.path.insert(0,str(Path.cwd()))
from launcher_lib.utils.basereader import MixReader
from NP2_compiler.tools.install_infantry_shield_resources import set_keys,pack_members
root=Path.cwd();out=root/".temp/tesla-transport";out.mkdir(exist_ok=True)
clone=Path(json.loads((root/".temp/patch-audit/staged.json").read_text())["clone"])
for name in ("expandmd99.mix","gamemd.exe"):
 p=clone/name;b=out/(name+".before");assert not b.exists(),"staging already exists";b.write_bytes(p.read_bytes())
(clone/"gamemd.exe").write_bytes((root/"gamemd.exe").read_bytes())
raw=(clone/"expandmd99.mix").read_bytes();ini=MixReader(raw).extract_raw("rulesmd.ini")
for w in ("TankBolt","TankBoltE","SuperTeslaTankBolt","SuperTeslaTankBoltE","AssaultBoltTank"):ini=set_keys(ini,w,{"FireInTransport":"yes"})
(clone/"expandmd99.mix").write_bytes(pack_members(raw,{"rulesmd.ini":ini}))
(out/"staged.json").write_text(json.dumps({"clone":str(clone)}))
print("Clone staged",clone)
