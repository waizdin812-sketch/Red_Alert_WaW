# -*- mode: python ; coding: utf-8 -*-
import struct
from pathlib import Path
from PyInstaller.utils.hooks import collect_data_files

native_arch = 'x64' if struct.calcsize('P') == 8 else 'x86'
native_benchmark = Path(SPECPATH) / 'launcher_lib/native/bin' / f'waw_cpu_bench_{native_arch}.dll'
re_capture_gate = Path(SPECPATH) / 'launcher_lib/native/bin/WawReCaptureGate.dll'
re_demo = Path(SPECPATH) / 'debug/re-seed-demo-20261031-v6'
if not native_benchmark.is_file():
    raise RuntimeError('Build CPU benchmark first: conda run -n waw2 python tools/build_cpu_benchmark.py')
if not re_capture_gate.is_file():
    raise RuntimeError('Missing EXE359 RE capture gate: launcher_lib/native/bin/WawReCaptureGate.dll')
if not all((re_demo / name).is_file() for name in ('player0.zip', 'player1.zip')):
    raise RuntimeError('Missing two-player RE seed demonstration bundles')

a = Analysis(
    ['WAWlauncher.py'],
    pathex=[],
    binaries=[(str(native_benchmark), 'launcher_lib/native/bin'),
              (str(re_capture_gate), 'launcher_lib/native/bin')],
    datas=[
        (str(Path(SPECPATH) / 'launcher_lib/native/fa2sp'), 'launcher_lib/native/fa2sp'),
        (str(Path(SPECPATH) / 'launcher_lib/ui/globe_font'), 'launcher_lib/ui/globe_font'),
        (str(Path(SPECPATH) / 'launcher_lib/ui/hologlobe_vectors.json.gz'), 'launcher_lib/ui'),
        (str(Path(SPECPATH) / 'launcher_lib/ui/typewriter.wav'), 'launcher_lib/ui'),
        (str(Path(SPECPATH) / 'launcher_lib/ui/hologlobe.png'), 'launcher_lib/ui'),
        (str(Path(SPECPATH) / 'src' / 'startup_credits.txt'), 'src'),
        (str(Path(SPECPATH) / 'tools' / 're_flight_probe.js'), 'tools'),
        (str(Path(SPECPATH) / 'tools' / 're_production_probe.js'), 'tools'),
        (str(Path(SPECPATH) / 'tools' / 're_production_writes.js'), 'tools'),
        (str(re_demo / 'player0.zip'), 'debug/re-seed-demo-20261031-v6'),
        (str(re_demo / 'player1.zip'), 'debug/re-seed-demo-20261031-v6'),
    ] + collect_data_files('imageio_ffmpeg') + collect_data_files('opencc'),
    hiddenimports=['frida'],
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
    upx_exclude=['WawReCaptureGate.dll'],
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
    upx_exclude=['WawReCaptureGate.dll'],
    name='StartGame',
)

# Artwork is supplied by the game installation in image/ beside StartGame.exe.
# Runtime paths are resolved by launcher_lib.utils.bundled_assets.
