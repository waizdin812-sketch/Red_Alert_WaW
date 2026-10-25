from pathlib import Path
import subprocess
import shutil
root = Path(__file__).resolve().parents[2]
source = Path(__file__).resolve().parent
build = root / 'build' / 'fixed_spawn_launcher'
build.mkdir(parents=True, exist_ok=True)
for name in ('spawn.ini', 'spawnmap.ini'):
    shutil.copyfile(root / name, build / name)
(build / 'config.rc').write_text('101 RCDATA "spawn.ini"'+chr(10)+'102 RCDATA "spawnmap.ini"'+chr(10), encoding='ascii')
compiler_env = Path('D:/Programs/VisualStudio/VS2022/VC/Auxiliary/Build/vcvars64.bat')
output = root / 'FixedSpawnLauncher.exe'
commands = [
    '@echo off',
    'call "'+str(compiler_env)+'" >nul',
    'if errorlevel 1 exit /b 1',
    'rc /nologo /fo config.res config.rc',
    'if errorlevel 1 exit /b 1',
    'cl /nologo /O1 /MT /DUNICODE /D_UNICODE "'+str(source/'main.c')+'" config.res user32.lib /Fe:"'+str(output)+'" /link /SUBSYSTEM:WINDOWS /OPT:REF /OPT:ICF',
    'exit /b %errorlevel%',
]
(build/'compile.cmd').write_text((chr(13)+chr(10)).join(commands), encoding='utf-8')
subprocess.run(['cmd.exe','/d','/c',str(build/'compile.cmd')],cwd=build,check=True)
print(output, output.stat().st_size, 'bytes')
