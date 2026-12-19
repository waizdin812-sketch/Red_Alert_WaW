"""Audited EXE359 native outgoing mission commands for owned experiments only."""
import hashlib
from pathlib import Path
import re
import pefile
from .audit_sync_binary import SHA256
from .audit_re_fixture_commands import inspect


def configuration(exe, role):
    if role not in ('sender','observer'): raise ValueError('Unknown fixture role')
    raw=Path(exe).read_bytes()
    if hashlib.sha256(raw).hexdigest()!=SHA256: raise ValueError('Audited EXE359 required')
    pe=pefile.PE(data=raw);base=pe.OPTIONAL_HEADER.ImageBase
    export=Path(__file__).resolve().parents[1]/'docs/mission-network-ghidra.txt'
    lookup={}
    for address,code in re.findall(r'^INSN ([0-9a-f]+) ([0-9a-f]+) ',export.read_text(encoding='utf-8'),re.M):
        va=int(address,16);data=bytes.fromhex(code)
        if pe.get_data(va-base,len(data))!=data: raise ValueError('Export bytes differ at '+address)
        lookup[va]=data
    targets={}
    for name,start,end in [('enqueue',0x646e90,0x646f62),('constructor',0x4c6860,0x4c68dd),
                           ('pack_target',0x6e6ab0,0x6e6b16)]:
        cursor=start;code=b''
        while cursor<end:
            ins=lookup[cursor];code+=ins;cursor+=len(ins)
        if cursor!=end: raise ValueError('Non-contiguous audited function '+name)
        targets[name]=dict(va=start,bytes=code.hex())
    targets['logic']=inspect(Path(exe))['targets']['logic_update_candidate']
    return dict(role=role,targets=targets,scope='Owned test; native outgoing queue, not historical RE evidence')
