"""Append changed crash artifacts after the owned game exits."""
from pathlib import Path
import hashlib
import json

def candidates(root):
    root=Path(root)
    return sorted(set(root.glob('SYNC*.TXT')) | {root/n for n in ('except.txt','syringe.log','DEBUG.txt')})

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
            if s.st_size>32*1024*1024:
                rows.append(dict(name=p.name,error='over 32 MiB artifact limit'));continue
            raw=p.read_bytes();after=p.stat()
            (dest/p.name).write_bytes(raw)
            rows.append(dict(name=p.name,size=len(raw),sha256=hashlib.sha256(raw).hexdigest(),
                stable_during_read=(s.st_size,s.st_mtime_ns)==(after.st_size,after.st_mtime_ns),
                attribution='Changed since launch baseline; not independent proof of incident identity'))
        except FileNotFoundError:pass
        except OSError as exc:rows.append(dict(name=p.name,error=str(exc)))
    meta['postgame_artifacts']=rows
    from .record_re_flight import save_manifest
    save_manifest(capture,meta)
