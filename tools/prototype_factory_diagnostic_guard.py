"""Build and emulate an EXE-internal guard payload, without writing a PE."""
import hashlib
import json
import struct
from pathlib import Path
import pefile
from unicorn import Uc,UC_ARCH_X86,UC_MODE_32,UC_HOOK_CODE
from unicorn.x86_const import *
from export_infantry_pe_evidence import EXPECTED_SHA256

CAVE=0x21000000  # Synthetic placement only; final PE section not assigned.
MESSAGE=CAVE+0x100
HOOK=0x4CA452

def relative(op,site,target):return op+struct.pack('<i',target-site-len(op)-4)

def payload(cave=CAVE,message=MESSAGE):
    code=bytearray(bytes.fromhex('8b4e5883c410')) # replay exact displaced instructions
    code+=b'\x85\xc9'
    code+=relative(b'\x0f\x85',cave+len(code),0x4CA458)
    code+=b'\x6a\x00'  # placeholder metadata value preserves the original stack shape
    code+=b'\x68'+struct.pack('<I',message)
    code+=relative(b'\xe8',cave+len(code),0x4068E0)
    code+=relative(b'\xe9',cave+len(code),0x4CA47E)
    return bytes(code)

def main():
    output=Path('log/re_factory_diagnostic_guard_prototype_20261111.json')
    if output.exists():raise FileExistsError(output)
    raw=Path('gamemd.exe').read_bytes();digest=hashlib.sha256(raw).hexdigest()
    assert digest==EXPECTED_SHA256
    pe=pefile.PE(data=raw,fast_load=True);mapped=pe.get_memory_mapped_image();base=pe.OPTIONAL_HEADER.ImageBase
    expected=bytes.fromhex('8b4e5883c410')
    assert pe.get_data(HOOK-base,6)==expected
    code=payload();patch=relative(b'\xe9',HOOK,CAVE)+b'\x90'
    cases=[]
    for patched in (False,True):
        for linked in (False,True):
            if not patched and not linked:continue # original null failure already independently reproduced
            u=Uc(UC_ARCH_X86,UC_MODE_32)
            u.mem_map(base,(max(len(mapped),pe.OPTIONAL_HEADER.SizeOfImage)+4095)&~4095);u.mem_write(base,mapped)
            obj,product,vt,sp=0x20000000,0x20002000,0x20004000,0x30008000
            u.mem_map(obj,0x10000);u.mem_map(0x30000000,0x10000);u.mem_map(CAVE,0x1000)
            u.mem_write(CAVE,code);u.mem_write(MESSAGE,b'[WAW RE] Factory.Object=NULL; object metadata skipped; CRC semantics unchanged\r\n\0')
            def w(a,v):u.mem_write(a,struct.pack('<I',v))
            def r(a):return struct.unpack('<I',bytes(u.mem_read(a,4)))[0]
            w(obj+0x58,product if linked else 0);w(product,vt);w(vt+0x2C,CAVE+0x200);w(vt+0x40,CAVE+0x210)
            # Synthetic product methods, return type and heap identifiers without side effects.
            u.mem_write(CAVE+0x200,b'\xb8\x03\x00\x00\x00\xc3')
            u.mem_write(CAVE+0x210,b'\xb8\x2a\x00\x00\x00\xc3')
            if patched:u.mem_write(HOOK,patch)
            registers={UC_X86_REG_ESI:obj,UC_X86_REG_EDI:0x12345678,UC_X86_REG_EBX:0x87654321,UC_X86_REG_EBP:0x30009000}
            for reg,value in registers.items():u.reg_write(reg,value)
            u.reg_write(UC_X86_REG_ESP,sp)
            logs=[];methods=[]
            def hook(engine,address,size,_):
                if address in (CAVE+0x200,CAVE+0x210):methods.append(hex(address))
                if address==0x4068E0:
                    esp=engine.reg_read(UC_X86_REG_ESP);fmt=r(esp+4)
                    logs.append(dict(format=hex(fmt),value=r(esp+8)))
                    # Explicit cdecl logger stub, emulate caller-saved clobbers.
                    engine.reg_write(UC_X86_REG_EAX,1);engine.reg_write(UC_X86_REG_ECX,0xDEADBEEF);engine.reg_write(UC_X86_REG_EDX,0xDEADBEEF)
                    engine.reg_write(UC_X86_REG_EIP,r(esp));engine.reg_write(UC_X86_REG_ESP,esp+4)
            u.hook_add(UC_HOOK_CODE,hook)
            u.emu_start(HOOK,0x4CA47E,timeout=1000000,count=300)
            assert u.reg_read(UC_X86_REG_EIP)==0x4CA47E
            # Null path skips both metadata calls and reaches the same caller-cleaned stack.
            actual_esp=u.reg_read(UC_X86_REG_ESP)
            assert actual_esp==sp+8, (patched,linked,hex(actual_esp),hex(sp+8),logs,methods,hex(u.reg_read(UC_X86_REG_EIP)))
            preserved=(UC_X86_REG_ESI,UC_X86_REG_EDI,UC_X86_REG_EBX,UC_X86_REG_EBP)
            assert all(u.reg_read(reg)==registers[reg] for reg in preserved)
            assert len(methods)==(2 if linked else 0)
            assert len(logs)==(2 if linked else 1)
            if not linked:assert logs[0]==dict(format=hex(MESSAGE),value=0), logs
            cases.append(dict(patched=patched,linked=linked,logs=logs,methods=methods,stack_after=hex(u.reg_read(UC_X86_REG_ESP)),passed=True))
    assert cases[0]['logs']==cases[2]['logs'] and cases[0]['methods']==cases[2]['methods'], (cases[0],cases[2])
    result=dict(binary_sha256=digest,hook=hex(HOOK),displaced=expected.hex(),prototype_cave=hex(CAVE),
                patch_bytes=patch.hex(),payload_bytes=code.hex(),cases=cases,passed=len(cases),
                limitations=['No PE written; cave placement is synthetic, not a deployable patch.',
                             'Original metadata branch and prototype execute with explicit logger and product-method substitutes.',
                             'Only through 4CA47E; downstream full CRC and real logger not executed.',
                             'No historical ring capture, disk persistence, NPSE compatibility or real gameplay validation.'])
    with output.open('x',encoding='utf-8')as f:json.dump(result,f,indent=2)
    print(json.dumps(dict(output=str(output),passed=len(cases))))

if __name__=='__main__':main()
