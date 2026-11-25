"""Rebuild the x86 diagnostic DLL; deploy only with explicit --deploy."""
import argparse
import hashlib
import json
import os
import shutil
import subprocess
import tempfile
from pathlib import Path
import pefile
from generate_layout import generate, SHA
from generate_checksum_fields import generate as generate_checksum_fields
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
def deploy(candidate):
    target=ROOT/'Fuck_RE.dll'
    if target.is_file():
        previous=hashlib.sha256(target.read_bytes()).hexdigest()
        backup=candidate.parent/f'Fuck_RE.before-{previous}.dll'
        if not backup.exists():shutil.copy2(target,backup)
    install(candidate.parent/'expand_history.exe', HERE/'expand_history.exe')
    install(candidate, target)

def install(candidate,target):
    # Replace only after a complete copy on the destination filesystem.
    with tempfile.NamedTemporaryFile(dir=target.parent,prefix='.'+target.name+'-',delete=False) as temp:
        staging=Path(temp.name)
    try:
        shutil.copy2(candidate,staging)
        os.replace(staging,target)
    finally:
        staging.unlink(missing_ok=True)

def main():
    p=argparse.ArgumentParser();p.add_argument('--compiler',required=True);p.add_argument('--deploy',action='store_true');a=p.parse_args()
    generate()
    generate_checksum_fields()
    work=ROOT/'.temp/fuck-re-build';work.mkdir(parents=True,exist_ok=True)
    candidate=work/'Fuck_RE.dll'
    command=[a.compiler,'-std=c++17','-O2','-Wall','-Wextra','-shared','-static',str(HERE/'Fuck_RE.cpp'),str(HERE/'Fuck_RE_GameHooks.cpp'),'-x','c++',str(HERE/'vendor/lz4/lz4.c'),'-o',str(candidate)]
    subprocess.run(command,check=True)
    reader_command=[a.compiler,'-std=c++17','-O2','-static',str(HERE/'expand_history.cpp'),
                    '-x','c++',str(HERE/'vendor/lz4/lz4.c'),'-o',str(work/'expand_history.exe')]
    subprocess.run(reader_command,check=True)
    pe=pefile.PE(str(candidate));assert pe.FILE_HEADER.Machine==0x14c
    hooks=next(s for s in pe.sections if s.Name.startswith(b'.syhks'))
    assert len(hooks.get_data().rstrip(bytes([0])))>32
    report=dict(exe_sha256=SHA,dll_sha256=hashlib.sha256(candidate.read_bytes()).hexdigest(),command=command,reader_command=reader_command,reader_sha256=hashlib.sha256((work/'expand_history.exe').read_bytes()).hexdigest(),deployed=False)
    if a.deploy:
        deploy(candidate);report['deployed']=True
    (work/'build.json').write_text(json.dumps(report,indent=2))
    print(json.dumps(report))
if __name__=='__main__':main()
