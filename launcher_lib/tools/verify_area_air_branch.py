"""Execute EXE359 area air-selection branches with synthetic memory only."""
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


def signed(value):
    value &= 0xffffffff
    return value if value<0x80000000 else value-0x100000000


def verify(exe):
    raw=exe.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=SHA256: raise ValueError('Unsupported image')
    pe=pefile.PE(data=raw)
    try:
        chunks=[(va,pe.get_data(va-pe.OPTIONAL_HEADER.ImageBase,size))
                for va,size in ((0xc2bd22,0x1c),(0xc2ef5d,0x2d))]
    finally: pe.close()
    exits={0x4893c3:'enter-air-candidate-enumeration',0x48955e:'skip-air-candidate-enumeration'}
    cases=[]
    for flag128 in (0,1):
        for flag129 in (0,1):
            for threshold in (-1,0,1,256):
                for floor in (0,100,0x7fffffff):
                    for delta in (-1,0,1,255,256,257):
                        height=signed(floor+delta)
                        cpu=Uc(UC_ARCH_X86,UC_MODE_32)
                        for page in (0xc2b000,0xc2e000,0x489000,0x100000,0x110000,0x200000):
                            cpu.mem_map(page,0x1000)
                        for va,code in chunks: cpu.mem_write(va,code)
                        warhead,coords,stack=0x100000,0x110000,0x200f00
                        cpu.mem_write(warhead+0x128,bytes([flag128,flag129]))
                        cpu.mem_write(warhead+0x1e4,struct.pack('<i',threshold))
                        cpu.mem_write(coords+8,struct.pack('<i',height))
                        for reg,value in ((UC_X86_REG_EAX,floor),(UC_X86_REG_ESI,warhead),
                                          (UC_X86_REG_EDI,coords),(UC_X86_REG_ESP,stack)):
                            cpu.reg_write(reg,value)
                        reached=[]
                        def stop(uc,address,size,data):
                            if address in exits: reached.append(address);uc.emu_stop()
                        cpu.hook_add(UC_HOOK_CODE,stop)
                        cpu.emu_start(0xc2bd22,0,count=30)
                        permits=(signed(floor)<height if not flag128 else
                                 bool(flag129) if threshold==0 else signed(floor+threshold)<=height)
                        expected=0x4893c3 if permits else 0x48955e
                        if reached!=[expected] or cpu.reg_read(UC_X86_REG_ESP)!=stack:
                            raise AssertionError((flag128,flag129,threshold,floor,height,reached,hex(expected)))
                        cases.append(dict(flag_128=flag128,flag_129=flag129,field_1e4=threshold,
                                          eax_input=floor,height=height,exit=hex(expected),path=exits[expected]))
    return dict(status='passed',exe_sha256=SHA256,cases=cases,
                code=[dict(address=hex(va),bytes=code.hex()) for va,code in chunks],
                evidence_kind='controlled-machine-code-emulation',
                limitations=['Synthetic flags/heights including signed overflow stress; not proof of real configured values.',
                             'Stops before target enumeration; no damage or multiplayer execution.',
                             'Field names remain raw offsets; source semantic labels are not binary proof.',
                             'No RE cause or fix established.'])


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--exe',type=Path,default=Path('gamemd.exe'))
    parser.add_argument('--output',type=Path,default=Path('docs/area-air-branch-validation.json'))
    args=parser.parse_args()
    result=verify(args.exe)
    args.output.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(dict(status=result['status'],cases=len(result['cases']),output=str(args.output))))


if __name__=='__main__': main()
