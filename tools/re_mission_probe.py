"""EXE359 local-validation mission call boundaries, verified against PE bytes."""
import hashlib
import json
from pathlib import Path
import pefile
from .audit_sync_binary import SHA256


def configuration(exe):
    raw=Path(exe).read_bytes()
    if hashlib.sha256(raw).hexdigest()!=SHA256:
        raise ValueError('Audited EXE359 required for mission transitions')
    pe=pefile.PE(data=raw,fast_load=True);base=pe.OPTIONAL_HEADER.ImageBase
    evidence=Path(__file__).resolve().parents[1]/'docs/network-mission-dispatch-audit-20261031.json'
    exported=json.loads(evidence.read_text(encoding='utf-8'))
    if exported['binary_sha256']!=SHA256: raise ValueError('Wrong mission audit binary')
    lookup={int(i['va'],16):i for w in exported['windows'] for i in w['instructions']}
    sites=[]
    for name,start,after,slot in [('convert',0x4c73aa,0x4c73b0,0x4a4),
        ('queue',0x4c73b9,0x4c73bf,0x1e8),('target',0x4c7467,0x4c746d,0x3c8),
        ('destination',0x4c747c,0x4c7482,0x480)]:
        call=lookup[start]
        if call['mnemonic']!='call' or f'0x{slot:x}' not in call['operands']:
            raise ValueError('Unexpected mission virtual call')
        if start+len(bytes.fromhex(call['bytes']))!=after:
            raise ValueError('Call return is not instruction boundary')
        windows={}
        for label,va in [('before',start),('after',after)]:
            cursor=va;window=b''
            while len(window)<5:
                ins=lookup[cursor];data=bytes.fromhex(ins['bytes'])
                if pe.get_data(cursor-base,len(data))!=data: raise ValueError('Mission code mismatch')
                window+=data;cursor+=len(data)
            windows[label]=window.hex()
        sites.append(dict(name=name,va=start,after=after,virtualOffset=slot,
                          bytes=windows['before'],afterBytes=windows['after']))
    return sites


def target_write_configuration(exe):
    raw=Path(exe).read_bytes()
    if hashlib.sha256(raw).hexdigest()!=SHA256: raise ValueError('Audited EXE359 required')
    pe=pefile.PE(data=raw,fast_load=True);base=pe.OPTIONAL_HEADER.ImageBase
    # Six-byte store followed by a six-byte load; non-overlapping hook windows.
    expected={0xc2b2f6:'89beb4020000',0xc2b2fc:'8b8eb4020000'}
    for va,code in expected.items():
        if pe.get_data(va-base,len(bytes.fromhex(code))).hex()!=code:
            raise ValueError('Target store bytes differ')
    return dict(va=0xc2b2f6,after=0xc2b2fc,offset=0x2b4,
                bytes=expected[0xc2b2f6],afterBytes=expected[0xc2b2fc])


def target_policy_configuration(exe):
    raw=Path(exe).read_bytes()
    if hashlib.sha256(raw).hexdigest()!=SHA256: raise ValueError('Audited EXE359 required')
    pe=pefile.PE(data=raw,fast_load=True);base=pe.OPTIONAL_HEADER.ImageBase
    # All windows are disjoint and begin on audited reachable instructions.
    expected=[('id-assignment',0x410230,'8b0d30b2a800'),
              ('field11c-method',0x739ec0,'83ec305355'),
              ('field11c-assign',0x73a768,'89b51c010000'),
              ('field11c-assigned',0x73a76e,'8a81e4050000'),
              ('association-check',0x7078b2,'8b861c010000'),
              ('association-store',0x7078d5,'899e1c010000'),
              ('association-exit',0x7078db,'8bbed0010000'),
              ('building-destruction',0x459f20,'568bf1e8c81dfeff'),
              ('invalidation-notify',0x7258d0,'515355568bf1'),
              ('invalidation-clear-call',0x707a33,'ff90c8030000'),
              ('invalidation-clear-return',0x707a39,'8b168bceff92fc010000'),
              ('timer-predicate',0x41bf40,'8b918c010000'),
              ('owner-call',0xc2b33f,'e80ce78cff'),
              ('clear',0xc2b348,'c786b402000000000000'),
              ('extension-exit',0xc2b352,'5958e9eb1badff')]
    sites=[]
    for name,va,code in expected:
        if pe.get_data(va-base,len(bytes.fromhex(code))).hex()!=code:
            raise ValueError('Target policy bytes differ')
        sites.append(dict(name=name,va=va,bytes=code))
    return sites


def mission_activation_configuration(exe):
    """Byte-gated queued-mission store and delayed consumer boundaries."""
    raw=Path(exe).read_bytes()
    if hashlib.sha256(raw).hexdigest()!=SHA256:raise ValueError('Audited EXE359 required')
    pe=pefile.PE(data=raw,fast_load=True);base=pe.OPTIONAL_HEADER.ImageBase
    expected=[('queue-store',0xc2bdb4,'8986b4000000'),
              ('queue-store-after',0xc2bdba,'83f80f'),
              ('activation-enter',0x5b3570,'8b81b4000000'),
              ('activation-return',0x5b3642,'c20800')]
    sites=[]
    for name,va,code in expected:
        if pe.get_data(va-base,len(bytes.fromhex(code))).hex()!=code:
            raise ValueError('Mission activation bytes differ at '+hex(va))
        sites.append(dict(name=name,va=va,bytes=code))
    return sites
