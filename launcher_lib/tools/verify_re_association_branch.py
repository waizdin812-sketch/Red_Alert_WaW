"""Exercise original EXE359 association-clear instructions in synthetic memory."""
import argparse
import hashlib
import itertools
import json
import struct
from pathlib import Path
import pefile
from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE
from unicorn.x86_const import UC_X86_REG_ESI, UC_X86_REG_EBP, UC_X86_REG_EBX
from tools.audit_sync_binary import SHA256
from tools.re_association_evidence import predicts_store


def verify(exe):
    raw=Path(exe).read_bytes()
    if hashlib.sha256(raw).hexdigest()!=SHA256: raise ValueError('Unsupported EXE')
    pe=pefile.PE(data=raw,fast_load=True)
    code=pe.get_data(0x7078b2-pe.OPTIONAL_HEADER.ImageBase,0x2f);pe.close()
    cases=[]
    for old,expired,alive,health,flag in itertools.product(
        (0,0x110000),(0,0x110000,0x120000),(0,1,255),(0,1,0xffffffff),(0,1,0xffffffff)):
        cpu=Uc(UC_ARCH_X86,UC_MODE_32)
        for page in (0x707000,0x100000,0x110000,0xa8e000): cpu.mem_map(page,0x1000)
        cpu.mem_write(0x7078b2,code)
        cpu.mem_write(0x10011c,struct.pack('<I',old))
        cpu.mem_write(0x110090,bytes([alive]))
        cpu.mem_write(0x11006c,struct.pack('<I',health))
        cpu.mem_write(0xa8e7ac,struct.pack('<I',flag))
        for reg,val in ((UC_X86_REG_ESI,0x100000),(UC_X86_REG_EBP,expired),(UC_X86_REG_EBX,0)):
            cpu.reg_write(reg,val)
        seen=[]
        def hook(uc,address,size,data):
            seen.append(address)
            if address==0x7078db: uc.emu_stop()
        cpu.hook_add(UC_HOOK_CODE,hook)
        cpu.emu_start(0x7078b2,0,count=20)
        operands=dict(old_value=old,expired_pointer=expired,zero_register=0,
            alive_raw=alive,health_raw=health,global_raw=flag)
        expected=predicts_store(operands)
        actual=struct.unpack('<I',cpu.mem_read(0x10011c,4))[0]
        if seen[-1]!=0x7078db or (0x7078d5 in seen)!=expected or actual!=(0 if expected else old):
            raise AssertionError((operands,seen,actual))
        cases.append(dict(operands,predicted_store=expected,observed_store=0x7078d5 in seen,actual_value=actual))
    return dict(status='passed',evidence_kind='controlled-machine-code-emulation',exe_sha256=SHA256,
        start='0x7078b2',stop='0x7078db',code=code.hex(),cases=cases,root_cause_confirmed=False,
        limitations=['Synthetic pointer/flag/health cases, not real gameplay or RE reproduction.',
                    'Stops before following instruction; does not prove caller reachability or field business meaning.'])


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--exe',type=Path,default=Path('gamemd.exe'))
    p.add_argument('--output',type=Path,required=True)
    args=p.parse_args()
    if args.output.exists(): raise FileExistsError(args.output)
    result=verify(args.exe)
    with args.output.open('x',encoding='utf-8') as f: json.dump(result,f,indent=2);f.write('\n')
    print(json.dumps(dict(status=result['status'],cases=len(result['cases']))))


if __name__=='__main__': main()
