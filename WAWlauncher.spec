# -*- mode: python ; coding: utf-8 -*-
import struct
from pathlib import Path
from PyInstaller.utils.hooks import collect_data_files

native_arch = 'x64' if struct.calcsize('P') == 8 else 'x86'
native_benchmark = Path(SPECPATH) / 'launcher_lib/native/bin' / f'waw_cpu_bench_{native_arch}.dll'
if not native_benchmark.is_file():
    raise RuntimeError('Build CPU benchmark first: conda run -n waw2 python tools/build_cpu_benchmark.py')

a = Analysis(
    ['WAWlauncher.py'],
    pathex=[],
    binaries=[(str(native_benchmark), 'launcher_lib/native/bin')],
    datas=[
        (str(Path(SPECPATH) / 'image' / 'flag'), 'image/flag'),
        (str(Path(SPECPATH) / 'image' / 'startup_intro.mp4'), 'image'),
        (str(Path(SPECPATH) / 'image' / 'startup_intro.png'), 'image'),
        (str(Path(SPECPATH) / 'src' / 'startup_credits.txt'), 'src'),
    ] + collect_data_files('imageio_ffmpeg'),
    hiddenimports=[],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='StartGame',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    uac_admin=True,
    codesign_identity=None,
    entitlements_file=None,
    icon=['logo_trans.png'],
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name='StartGame',
)
