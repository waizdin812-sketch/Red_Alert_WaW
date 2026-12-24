"""Construct a pristine-hook fixture without changing the installed executable."""
from pathlib import Path
import struct
import tempfile
from NP2_compiler.patch.fix_rng import _va_offset
NAMES=("sensor_separation","ai_ignore_neutral","ai_superweapon_targeting","animation_infantry_owner","equivalent_prerequisites","country_hunter_seeker")

def baseline():
    import importlib
    root=Path(__file__).resolve().parents[2]
    data=bytearray((root/"NP2_compiler/base/gamemd.exe").read_bytes())
    for name in NAMES:
        mod=importlib.import_module("NP2_compiler.patch."+name)
        for site, (_, original) in mod.HOOKS.items():
            off=_va_offset(data,site);data[off:off+len(original)]=original
    # Keep installed payload sections available for remove/reapply checks.
    path=Path(tempfile.gettempdir())/"patch-audit/baseline.exe"
    path.parent.mkdir(parents=True,exist_ok=True)
    if not path.exists() or path.read_bytes()!=data:path.write_bytes(data)
    return path
