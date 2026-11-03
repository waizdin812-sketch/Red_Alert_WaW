"""Compare offline reconstruction against emulated original EXE359 instructions.

No target process is launched or modified. Unicorn runs the self-contained
initializer with bounded instructions, a separate stack and a fresh RNG object.
"""
import argparse
import hashlib
import json
from pathlib import Path
import random
import struct

from .re_rng_model import EXE_SHA256,initialize


def verify(exe):
    import pefile
    from unicorn import Uc, UC_ARCH_X86, UC_MODE_32
    from unicorn.x86_const import UC_X86_REG_ESP,UC_X86_REG_ECX,UC_X86_REG_EIP
    raw=exe.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=EXE_SHA256: raise ValueError('Unsupported EXE')
    pe=pefile.PE(data=raw)
    try:
        image=pe.get_memory_mapped_image()
        base=pe.OPTIONAL_HEADER.ImageBase
        size=(len(image)+4095)&~4095
        rng=random.Random(359)
        seeds=[0,1,585333145,585333146,0x7fffffff,0x80000000,0xffffffff]+[rng.getrandbits(32) for _ in range(25)]
        results=[]
        for seed in seeds:
            vm=Uc(UC_ARCH_X86,UC_MODE_32)
            vm.mem_map(base,size);vm.mem_write(base,image)
            vm.mem_map(0x2000000,0x10000)
            vm.mem_map(0x2100000,0x1000)
            vm.mem_map(0x2200000,0x1000)
            vm.mem_write(0x2008000,struct.pack('<II',0x2200000,seed))
            vm.reg_write(UC_X86_REG_ESP,0x2008000)
            vm.reg_write(UC_X86_REG_ECX,0x2100000)
            vm.emu_start(0x65c6d0,0x2200000,count=100000)
            if vm.reg_read(UC_X86_REG_EIP)!=0x2200000: raise RuntimeError('Initializer did not return within instruction budget')
            state=bytes(vm.mem_read(0x2100000,1012))
            actual=dict(disabled=state[0],i=struct.unpack_from('<I',state,4)[0],
                        j=struct.unpack_from('<I',state,8)[0],table=list(struct.unpack_from('<250I',state,12)))
            expected=initialize(seed)
            results.append(dict(seed=seed,matches=actual==expected,
                returned_esp=vm.reg_read(UC_X86_REG_ESP),table_sha256=hashlib.sha256(state[12:]).hexdigest()))
        return dict(exe_sha256=EXE_SHA256,entry='0x65c6d0',kind='offline-original-instruction-emulation',
                    tested_seeds=len(seeds),all_match=all(r['matches'] and r['returned_esp']==0x2008008 for r in results),
                    results=results,limitations=['Self-contained initializer only; does not emulate the whole game or diagnose historical RE.'])
    finally: pe.close()


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--exe',type=Path,default=Path('gamemd.exe'))
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    result=verify(args.exe)
    args.output.write_text(json.dumps(result,indent=2),encoding='utf-8')
    print(json.dumps({k:v for k,v in result.items() if k!='results'}))
    return 0 if result['all_match'] else 1


if __name__=='__main__': raise SystemExit(main())
