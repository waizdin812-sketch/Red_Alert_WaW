"""Rebuild the x86 diagnostic DLL; deploy only with explicit --deploy."""
import argparse
import hashlib
import json
import shutil
import subprocess
from pathlib import Path
import pefile
from generate_layout import generate, SHA
from generate_checksum_fields import generate as generate_checksum_fields
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
def main():
    p=argparse.ArgumentParser();p.add_argument('--compiler',required=True);p.add_argument('--deploy',action='store_true');a=p.parse_args()
    generate()
    generate_checksum_fields()
    work=ROOT/'.temp/fuck-re-build';work.mkdir(parents=True,exist_ok=True)
    candidate=work/'Fuck_RE.dll'
    command=[a.compiler,'-std=c++17','-O2','-Wall','-Wextra','-shared','-static',str(HERE/'Fuck_RE.cpp'),str(HERE/'Fuck_RE_GameHooks.cpp'),'-o',str(candidate)]
    subprocess.run(command,check=True)
    pe=pefile.PE(str(candidate));assert pe.FILE_HEADER.Machine==0x14c
    hooks=next(s for s in pe.sections if s.Name.startswith(b'.syhks'))
    assert len(hooks.get_data().rstrip(bytes([0])))>32
    report=dict(exe_sha256=SHA,dll_sha256=hashlib.sha256(candidate.read_bytes()).hexdigest(),command=command,deployed=False)
    if a.deploy:
        backup=work/'Fuck_RE.before-deploy.dll'
        if not backup.exists():shutil.copy2(ROOT/'Fuck_RE.dll',backup)
        shutil.copy2(candidate,ROOT/'Fuck_RE.dll');report['deployed']=True
    (work/'build.json').write_text(json.dumps(report,indent=2))
    print(json.dumps(report))
if __name__=='__main__':main()
