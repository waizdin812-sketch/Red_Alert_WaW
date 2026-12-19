"""Execute EXE359 linked-object branch in Unicorn, not a live game/replay."""
import argparse
import hashlib
import json
import struct
from pathlib import Path
import pefile
from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE
from unicorn.x86_const import UC_X86_REG_EAX, UC_X86_REG_ESI, UC_X86_REG_EDI, UC_X86_REG_ESP
try:
    from .audit_sync_binary import SHA256
except ImportError:
    from audit_sync_binary import SHA256


def verify(exe):
    digest=hashlib.sha256(exe.read_bytes()).hexdigest()
    if digest!=SHA256: raise ValueError('Only audited EXE359 is supported')
    pe=pefile.PE(str(exe))
    try:
        chunks=[(address,pe.get_data(address-pe.OPTIONAL_HEADER.ImageBase,size))
                for address,size in [(0xc33d90,0x25),(0x473450,4),(0x44258d,0x29)]]
    finally: pe.close()
    outcomes={0x4425f4:'skip-current-link',0x4425b6:'damage-linked-object',0x44259d:'send-leave-command'}
    cases=[]
    for matches_first in (False,True):
        for distance in (-1,0,255,256,257):
            for flag in (0,1):
                cpu=Uc(UC_ARCH_X86,UC_MODE_32)
                for page in (0xc33000,0x473000,0x442000,0x100000,0x110000,0x200000):
                    cpu.mem_map(page,0x1000)
                cpu.mem_map(0x120000,0x2000)
                for address,code in chunks: cpu.mem_write(address,code)
                building,linked,typeptr=0x100000,0x110000,0x120000
                cpu.mem_write(building+0x118,struct.pack('<I',linked if matches_first else 0))
                cpu.mem_write(building+0x520,struct.pack('<I',typeptr))
                cpu.mem_write(typeptr+0x16cb,bytes([flag]))
                stack=0x200f00
                for reg,value in [(UC_X86_REG_ESI,building),(UC_X86_REG_EDI,linked),
                    (UC_X86_REG_EAX,distance&0xffffffff),(UC_X86_REG_ESP,stack)]: cpu.reg_write(reg,value)
                reached=[]
                def stop(uc,address,size,data):
                    if address in outcomes:
                        reached.append(address);uc.emu_stop()
                cpu.hook_add(UC_HOOK_CODE,stop)
                cpu.emu_start(0xc33d90,0,count=80)
                expected=('skip-current-link' if matches_first else
                          'damage-linked-object' if distance<256 or flag else 'send-leave-command')
                actual=outcomes.get(reached[0]) if reached else None
                if actual!=expected or cpu.reg_read(UC_X86_REG_ESP)!=stack:
                    raise AssertionError((matches_first,distance,flag,expected,actual))
                cases.append(dict(matches_field_118=matches_first,distance_input=distance,
                    type_flag_16cb=flag,path=actual,exit=hex(reached[0])))
    return dict(status='passed',exe_sha256=digest,cases=cases,
        code=[dict(address=hex(a),bytes=b.hex()) for a,b in chunks],
        evidence_kind='controlled-machine-code-emulation',
        limitations=['Synthetic memory/inputs; no multiplayer, game state, or RE reproduced.',
            'Begins after distance calculation; does not prove its result or field values in a real match.',
            'Stops before damage/send/skip handlers; their side effects remain unexecuted.',
            'Negative input checks signed branch semantics only, not expected game distance.'])


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--exe',type=Path,default=Path('gamemd.exe'))
    parser.add_argument('--output',type=Path,default=Path('docs/airfield-branch-validation.json'))
    args=parser.parse_args();result=verify(args.exe)
    args.output.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(dict(status=result['status'],cases=len(result['cases']),
        paths=sorted({c['path'] for c in result['cases']}),output=str(args.output))))

if __name__=='__main__': main()
