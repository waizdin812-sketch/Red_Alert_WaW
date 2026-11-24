"""Build the one distributable x86 DLL; it is never copied into the game."""
import hashlib, json, os, subprocess
from pathlib import Path
import pefile
from build_windows import HERE, TOOLCHAIN, ARCHIVE_SHA

GAME_SHA='6106557fab93c9be51e8d160a76d09be0befaa2c929e23ef94f81232b062fdc5'

def build():
    archive=HERE/'toolchain'/(TOOLCHAIN+'.tar.xz')
    assert hashlib.sha256(archive.read_bytes()).hexdigest()==ARCHIVE_SHA
    assert hashlib.sha256((HERE.parents[1]/'gamemd.exe').read_bytes()).hexdigest()==GAME_SHA
    compiler=HERE/'toolchain'/TOOLCHAIN/'bin/i686-w64-mingw32-clang++'
    (HERE/'build/tmp').mkdir(parents=True,exist_ok=True)
    env=dict(os.environ,TMPDIR='/tmp')
    out=Path('/tmp/duohe.dll')
    cmd=[str(compiler),'-std=c++17','-O2','-Wall','-Wextra','-Werror','-shared','-static','-pthread',
         '-I'+str(HERE/'build'),str(HERE/'sync_worker.cpp'),str(HERE/'distance_worker.cpp'),
         str(HERE/'sync_adapter.cpp'),str(HERE/'path_geometry_worker.cpp'),
         str(HERE/'duohe_runtime.cpp'),'-o',str(out)]
    subprocess.run(cmd,check=True,env=env)
    pe=pefile.PE(str(out)); (HERE/'build/duohe.dll').write_bytes(out.read_bytes()); out=HERE/'build/duohe.dll'
    exports={s.name.decode() for s in pe.DIRECTORY_ENTRY_EXPORT.symbols}
    required={'SyringeHandshake','DuoheSyncPrefix','sync_compute','distance_batch',
              'distance_one','sync_shutdown','distance_shutdown','duohe_shutdown','duohe_initialize'}
    required |= {'path_geometry_one','path_geometry_batch'}
    assert required<=exports
    imports={e.dll.decode().lower() for e in pe.DIRECTORY_ENTRY_IMPORT}
    assert imports<= {'kernel32.dll','msvcrt.dll'}
    report={'status':'unified-experimental-dll-not-deployed','game_sha256':GAME_SHA,
            'dll_sha256':hashlib.sha256(out.read_bytes()).hexdigest(),'machine':hex(pe.FILE_HEADER.Machine),
            'imports':sorted(imports),'exports':sorted(exports),'command':cmd,
            'modules':['sync checksum candidate','distance batch candidate'],
            'pathfinding':'snapshot geometry leaf only; full search not integrated','default_sync_prefix':0}
    (HERE/'build/unified_build.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report,indent=2))
    return out
if __name__=='__main__': print(build())
