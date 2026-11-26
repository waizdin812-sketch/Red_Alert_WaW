"""Build and install the editor using the launcher's Windows Python interpreter."""
import os
from pathlib import Path
import shutil
import struct
import subprocess

HERE = Path(__file__).resolve().parent


def main():
    if os.name != 'nt':
        raise SystemExit('Run this build with the Windows Python used by the launcher.')
    msbuild = shutil.which('MSBuild.exe')
    if not msbuild:
        vswhere = Path(os.environ['ProgramFiles(x86)']) / 'Microsoft Visual Studio/Installer/vswhere.exe'
        matches = subprocess.check_output([
            str(vswhere), '-latest', '-products', '*', '-requires',
            'Microsoft.VisualStudio.Component.VC.ATLMFC', '-find', r'MSBuild\**\Bin\MSBuild.exe',
        ], text=True).splitlines()
        if not matches:
            raise SystemExit('MSBuild with the Visual C++ MFC component was not found.')
        msbuild = matches[0]
    platform = 'x64' if struct.calcsize('P') == 8 else 'Win32'
    subprocess.run([msbuild, str(HERE / 'MissionEditor.sln'), '/m', '/p:Configuration=Release',
                    f'/p:Platform={platform}'], cwd=HERE, check=True)
    output = HERE / 'dist/FinalAlert2YR'
    for name in ('WawFA2sp.dll', 'FAData.ini', 'FALanguage.ini'):
        if not (output / name).is_file():
            raise SystemExit(f'Missing build output: {output / name}')
    target = HERE.parents[1] / 'launcher_lib/native/fa2sp'
    shutil.copytree(output, target, dirs_exist_ok=True,
                    ignore=shutil.ignore_patterns('*.exe', '*.pdb', '*.exp', '*.lib', '*.ilk'))


if __name__ == '__main__':
    main()
