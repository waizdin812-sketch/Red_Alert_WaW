# -*- mode: python ; coding: utf-8 -*-
from pathlib import Path

project = Path(SPECPATH).resolve()
root = project.parent
icon = root / 'RA2MD.ico'

a = Analysis(
    [str(project / 'main.py')],
    pathex=[str(root)],
    datas=[(str(project / 'base' / 'gamemd.exe'), 'base'),
           (str(project / 'base' / 'Ares-promoted-sound.dll'), 'base'),
           (str(icon), '.')],
)
pyz = PYZ(a.pure)
exe = EXE(pyz, a.scripts, a.binaries, a.datas, name='NP2Compiler',
          console=False, upx=False, icon=str(icon))
