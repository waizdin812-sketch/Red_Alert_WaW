"""Append changed crash artifacts after the owned game exits."""
from pathlib import Path
import hashlib
import json
import shutil

def candidates(root):
    root=Path(root)
    return sorted(p for p in root.iterdir() if p.is_file() and (
        (p.name.upper().startswith('SYNC') and p.suffix.lower()=='.txt') or
        p.name.lower() in ('except.txt','syringe.log','debug.txt')))

def baseline(root):
    result={}
    for p in candidates(root):
        try:
            s=p.stat();result[p.name]=(s.st_size,s.st_mtime_ns)
        except OSError:pass
    return result

def append_final(root,capture,before):
    capture=Path(capture);mp=capture/'manifest.json'
    if not mp.is_file():return
    meta=json.loads(mp.read_text(encoding='utf-8'))
    dest=capture/'postgame-artifacts';dest.mkdir(exist_ok=True)
    rows=[]
    for p in candidates(root):
        try:
            s=p.stat()
            if before.get(p.name)==(s.st_size,s.st_mtime_ns):continue
            shutil.copy2(p,dest/p.name)
            after=p.stat()
            digest=hashlib.sha256()
            with (dest/p.name).open('rb') as source:
                for chunk in iter(lambda:source.read(1024*1024),b''):digest.update(chunk)
            rows.append(dict(name=p.name,size=(dest/p.name).stat().st_size,sha256=digest.hexdigest(),
                stable_during_read=(s.st_size,s.st_mtime_ns)==(after.st_size,after.st_mtime_ns),
                attribution='Changed since launch baseline; not independent proof of incident identity'))
        except FileNotFoundError:pass
        except OSError as exc:rows.append(dict(name=p.name,error=str(exc)))
    meta['postgame_artifacts']=rows
    from .record_re_flight import save_manifest
    save_manifest(capture,meta)
