"""Build the native room benchmark with MSVC, matching the active Python ABI.

Run from the repository root: conda run -n waw2 python launcher_lib/tools/build_cpu_benchmark.py
Players need neither this tool nor a compiler; the static-CRT DLL is shipped.
"""
import ctypes
import os
from pathlib import Path
import shutil
import subprocess
import tempfile


ROOT = Path(__file__).resolve().parents[2]


def build():
    if os.name != 'nt':
        raise SystemExit('The launcher CPU benchmark requires Windows/MSVC.')
    arch = 'x64' if ctypes.sizeof(ctypes.c_void_p) == 8 else 'x86'
    vswhere = Path(os.environ.get('ProgramFiles(x86)', r'C:\Program Files (x86)')) / (
        'Microsoft Visual Studio/Installer/vswhere.exe')
    installation = subprocess.check_output([
        str(vswhere), '-latest', '-products', '*', '-requires',
        'Microsoft.VisualStudio.Component.VC.Tools.x86.x64', '-property',
        'installationPath'], text=True).strip()
    vcvars = Path(installation) / 'VC/Auxiliary/Build/vcvarsall.bat'
    if not installation or not vcvars.is_file():
        raise SystemExit('Install Visual Studio C++ build tools before building this DLL.')
    output = ROOT / 'launcher_lib/native/bin' / f'waw_cpu_bench_{arch}.dll'
    with tempfile.TemporaryDirectory(prefix='waw-cpu-build-') as temp:
        temp = Path(temp)
        dll = temp / output.name
        exports = temp / 'benchmark.def'
        exports.write_text('EXPORTS\nwaw_cpu_benchmark_version\nwaw_cpu_benchmark_selftest\n'
                           'waw_cpu_benchmark_counts\n', encoding='ascii')
        compile_command = [
            'cl', '/nologo', '/O2', '/std:c++17', '/EHsc', '/LD', '/MT',
            '/fp:precise', '/W4', '/Brepro',
            str(ROOT / 'launcher_lib/native/cpu_benchmark.cpp'),
            '/Fe:' + str(dll), '/Fo:' + str(temp / 'benchmark.obj'),
            '/link', '/INCREMENTAL:NO', '/DEF:' + str(exports),
        ]
        batch = temp / 'build.bat'
        batch.write_text('@echo off\ncall "' + str(vcvars) + '" ' + arch + ' >nul\n'
                         'if errorlevel 1 exit /b 1\n' + subprocess.list2cmdline(compile_command)
                         + '\nexit /b %errorlevel%\n', encoding='mbcs')
        subprocess.run(['cmd.exe', '/d', '/c', str(batch)], cwd=temp, check=True)
        output.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(dll, output)
    print(f'Built {output}')


if __name__ == '__main__':
    build()
