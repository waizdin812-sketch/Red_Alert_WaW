"""Separate distance experiment; does not overwrite the tested sync candidate."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import pefile
from build_windows import TOOLCHAIN, ARCHIVE_SHA
HERE=Path(__file__).resolve().parent
SHA='6106557fab93c9be51e8d160a76d09be0befaa2c929e23ef94f81232b062fdc5'
def build():
    assert hashlib.sha256((HERE/'toolchain'/(TOOLCHAIN+'.tar.xz')).read_bytes()).hexdigest()==ARCHIVE_SHA
    assert hashlib.sha256((HERE.parents[1]/'gamemd.exe').read_bytes()).hexdigest()==SHA
    compiler=HERE/'toolchain'/TOOLCHAIN/'bin/i686-w64-mingw32-clang++'
    env=dict(os.environ,TMPDIR=str(HERE/'build/tmp'))
    (HERE/'build/tmp').mkdir(exist_ok=True,parents=True)
    outputs={}
    for source,target,flags in [
        ('distance_worker.cpp','duohe_distance_candidate.dll',['-shared','-pthread']),
        ('windows_distance_smoke.cpp','duohe_distance_smoke.exe',['-Wl,--image-base,0x10000000'])]:
        command=[str(compiler),'-std=c++17','-O2','-Wall','-Wextra','-Werror','-static',*flags,str(HERE/source),'-o',str(HERE/'build'/target)]
        print('Building '+target,flush=True)
        subprocess.run(command,check=True,env=env)
        pe=pefile.PE(str(HERE/'build'/target))
        outputs[target]={'sha256':hashlib.sha256((HERE/'build'/target).read_bytes()).hexdigest(),
                         'source_sha256':hashlib.sha256((HERE/source).read_bytes()).hexdigest(),
                         'machine':hex(pe.FILE_HEADER.Machine),'command':command}
    report={'status':'independent-distance-kernel-not-hooked-into-game','original_sha256':SHA,'outputs':outputs}
    (HERE/'build/distance_build.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report,indent=2))
if __name__=='__main__': build()
