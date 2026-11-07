"""Read-only evidence for 359 type vtable +0x94; does not execute the game."""
import argparse
import json
import struct
from pathlib import Path
import capstone
import pefile
if __package__:
    from .audit_sync_binary import audit
else:
    from audit_sync_binary import audit


def inspect(path):
    identity=audit(path)
    pe=pefile.PE(str(path))
    decoder=capstone.Cs(capstone.CS_ARCH_X86,capstone.CS_MODE_32)
    tables=[]
    for kind,start in [('UnitType',0x7470D0),('BuildingType',0x45DD90),('InfantryType',0x5236A0),('AircraftType',0x41C8B0)]:
        prefix=[]
        for ins in decoder.disasm(pe.get_data(start-0x400000,2600),start):
            prefix.append(dict(address=hex(ins.address),bytes=ins.bytes.hex(),instruction=ins.mnemonic+' '+ins.op_str))
            if ins.mnemonic=='mov' and ins.op_str.startswith('dword ptr [esi], 0x'):
                table=int(ins.op_str.split(', ')[1],16)
                target=struct.unpack('<I',pe.get_data(table+0x94-0x400000,4))[0]
                tables.append(dict(kind=kind,constructor=hex(start),store=hex(ins.address),
                    vtable=hex(table),slot=hex(table+0x94),target=hex(target),constructor_prefix=prefix))
                break
        else: raise ValueError('No primary table assignment found: '+kind)
    functions={}
    for target in sorted({int(t['target'],16) for t in tables}):
        if target!=0x5F7900: raise ValueError('Unexpected factory lookup target')
        functions[hex(target)]=[dict(address=hex(ins.address),bytes=ins.bytes.hex(),
            instruction=ins.mnemonic+' '+ins.op_str)
            for ins in decoder.disasm(pe.get_data(target-0x400000,0x18C),target)]
        rows=functions[hex(target)]
        if not rows or int(rows[-1]['address'],16)+len(rows[-1]['bytes'])//2!=0x5F7A8C:
            raise ValueError('Incomplete factory function window')
    pe.close()
    return dict(sha256=identity['sha256'],evidence_kind='static-file-bytes',tables=tables,
                function_prefixes=functions,limitations=['Constructor prefixes are bounded linear decoding; no runtime instance or factory selection is observed.'])


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--exe',type=Path,default=Path('gamemd.exe'))
    parser.add_argument('--output',type=Path,default=Path('docs/factory-path-audit.json'))
    args=parser.parse_args()
    result=inspect(args.exe)
    args.output.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'sha256':result['sha256'],'output':str(args.output),
        'function_windows':list(result['function_prefixes'])}))
    print(json.dumps([{k:v for k,v in t.items() if k!='constructor_prefix'} for t in result['tables']]))


if __name__=='__main__': main()
