"""Author shield resources into MIX; runtime never reads loose INI files."""
import argparse, hashlib, json, struct, sys
from pathlib import Path
from datetime import datetime
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from launcher_lib.utils.basereader import MixReader

def set_keys(raw,section,values):
    lines=raw.decode("latin1").splitlines(); out=[]; active=False; found=False
    for line in lines:
        token=line.split(";",1)[0].strip()
        if token.startswith("[") and token.endswith("]"):
            if active:
                out.extend(k+"="+str(v) for k,v in values.items());active=False
            active=token[1:-1].lower()==section.lower()
            found=found or active
        if active and "=" in line and line.split("=",1)[0].strip().lower() in {k.lower() for k in values}:continue
        out.append(line)
    if not found:out.append("["+section+"]")
    if active or not found:out.extend(k+"="+str(v) for k,v in values.items())
    return (chr(13)+chr(10)).join(out).encode("latin1")+bytes([13,10])

def pack_members(original,replacements):
    reader=MixReader(original); remaining={reader.filename_to_key(k):v for k,v in replacements.items()}
    rows=[];body=bytearray()
    for e in reader.entries:
        b=remaining.pop(e.hash,reader.read(e));rows.append((e.hash,len(body),len(b)));body.extend(b)
    for key,b in sorted(remaining.items()):
        rows.append((key,len(body),len(b)));body.extend(b)
    # Westwood looks up signed 32-bit IDs with binary search.
    rows.sort(key=lambda row: row[0] if row[0]<0x80000000 else row[0]-0x100000000)
    result=bytes(4)+struct.pack("<HI",len(rows),len(body))+b"".join(struct.pack("<III",*r) for r in rows)+body
    check=MixReader(result);changed={reader.filename_to_key(k) for k in replacements}
    for e in reader.entries:
        if e.hash not in changed:assert reader.read(e)==check.read(check.hash_map[e.hash])
    for k,v in replacements.items():assert check.extract_raw(k)==v
    return result

def install(archive,trigger=40,capacity=100):
    original=archive.read_bytes();r=MixReader(original)
    rules,art=r.extract_raw("rulesmd.ini"),r.extract_raw("artmd.ini")
    if rules is None or art is None:raise ValueError("MIX must contain rulesmd.ini and artmd.ini")
    # The patch supplies the mechanic; unit types opt in through their own
    # InfantryShield.Enabled=1. Global defaults must leave shields disabled.
    rules=set_keys(rules,"General",{"InfantryShield.Enabled":0,"InfantryShield.TriggerPercent":trigger,"InfantryShield.Capacity":capacity})
    if not any(line.split(b"=",1)[-1].strip().upper()==b"WAWSHLD" for line in rules.splitlines() if b"=" in line):
        rules=set_keys(rules,"Animations",{"987654":"WAWSHLD"})
    from tools.build_infantry_shield_assets import ART
    art=set_keys(art,"WAWSHLD",dict(line.split("=",1) for line in ART.splitlines() if "=" in line))
    assets=ROOT/"launcher_lib/core/patch/infantry_shield_assets"
    data=pack_members(original,{"rulesmd.ini":rules,"artmd.ini":art,"WAWSHLD.shp":(assets/"WAWSHLD.shp").read_bytes()})
    if data==original:return {"changed":False}
    backup=archive.parent/".temp/infantry-shield"/("resources-backup-"+datetime.now().strftime("%Y%m%d-%H%M%S-%f"))
    backup.mkdir(parents=True);(backup/archive.name).write_bytes(original)
    tmp=archive.with_suffix(".shield.tmp");tmp.write_bytes(data);tmp.replace(archive)
    result={"changed":True,"archive":str(archive),"backup":str(backup),"sha256":hashlib.sha256(data).hexdigest()}
    (backup/"manifest.json").write_text(json.dumps(result,indent=2));return result

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("archive",type=Path)
    p.add_argument("--trigger",type=int,choices=(30,40),default=40);p.add_argument("--capacity",type=int,default=100)
    a=p.parse_args()
    if a.capacity<=0:p.error("capacity must be positive")
    print(json.dumps(install(a.archive.resolve(),a.trigger,a.capacity),indent=2))
