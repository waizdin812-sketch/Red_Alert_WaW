"""EXE359-only map fixture diagnostics; does not change game inputs or results."""
import hashlib
from pathlib import Path
import re
import struct
import capstone
import pefile
from .audit_sync_binary import SHA256


def damage_branches(exe):
    from .audit_airfield_damage import inspect
    evidence=inspect(Path(exe))
    lookup={int(r['address'],16):bytes.fromhex(r['bytes'])
            for f in evidence['functions'].values() for r in f['instructions']}
    sites=[]
    for va,name in [(0x4422db,'building-radio-capacity'),(0x442301,'building-radio-candidate'),
                    (0x44242a,'building-base-damage-result'),
                    (0xc33d9c,'building-linked-relationship'),
                    (0xc33da5,'building-linked-distance'),
                    (0x44258d,'building-linked-type-check'),
                    (0x44259d,'building-linked-release-path'),
                    (0x4425b6,'building-linked-damage-path'),
                    (0x4425f4,'building-linked-iteration-end'),
                    (0x4165f1,'aircraft-base-damage-result'),
                    (0xc2e82f,'aircraft-death-extension-entry')]:
        cursor=va;window=b''
        while len(window)<5:
            data=lookup[cursor];window+=data;cursor+=len(data)
        sites.append(dict(va=va,name=name,bytes=window.hex()))
    return sites


def configuration(exe):
    raw=Path(exe).read_bytes()
    if hashlib.sha256(raw).hexdigest()!=SHA256:
        raise ValueError('Map loader diagnostics require audited EXE359')
    pe=pefile.PE(data=raw)
    base=pe.OPTIONAL_HEADER.ImageBase
    lookup={}
    for filename in ('map-building-loader-ghidra.txt','map-aircraft-loader-ghidra.txt'):
        export=Path(__file__).resolve().parents[1]/'docs'/filename
        for address,code in re.findall(r'^INSN ([0-9a-f]+) ([0-9a-f]+) ',export.read_text(encoding='utf-8'),re.M):
            va=int(address,16); data=bytes.fromhex(code)
            if pe.get_data(va-base,len(data))!=data:
                raise ValueError('Ghidra instruction mismatch at '+address)
            lookup[va]=data
    specs=[(0x44F8A8,'building-owner-input'),(0x44F8AD,'building-owner-result'),
           (0x74330F,'unit-owner-input'),(0x743314,'unit-owner-result'),
           (0x44F8F2,'building-type-input'),(0x44F8F7,'building-type-result'),
           (0x44FB27,'building-created'),(0x44FBFF,'building-placement-result'),
           (0x7435D6,'unit-placement-result'),
           (0x41B17D,'aircraft-owner-input'),(0x41B182,'aircraft-owner-result'),
           (0x41B3A1,'aircraft-placement-result')]
    sites=[]
    for va,name in specs:
        cursor=va; window=b''
        while len(window)<5:
            data=lookup[cursor];window+=data;cursor+=len(data)
        sites.append(dict(va=va,name=name,bytes=window.hex()))
    target=struct.unpack('<I',pe.get_data(0x7E3EBC+0x20-base,4))[0]
    decoder=capstone.Cs(capstone.CS_ARCH_X86,capstone.CS_MODE_32)
    window=b''
    for ins in decoder.disasm(pe.get_data(target-base,32),target):
        window+=ins.bytes
        if len(window)>=5: break
    if len(window)<5: raise ValueError('Cannot decode building deletion entry')
    sites.append(dict(va=target,name='building-delete',bytes=window.hex()))
    return sites


if __name__=='__main__':
    import json
    print(json.dumps(configuration(Path('gamemd.exe')),indent=2))
