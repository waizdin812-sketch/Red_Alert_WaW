"""Execute complete Factory diagnostic/CRC body with declared callee substitutes."""
import argparse
import hashlib
import json
import struct
from pathlib import Path
import pefile
from unicorn import Uc,UC_ARCH_X86,UC_MODE_32,UC_HOOK_CODE
from unicorn.x86_const import *


def execute(path,linked,real_crc=False,pending=0,crc_body_reference=False):
    p=pefile.PE(str(path));u=Uc(UC_ARCH_X86,UC_MODE_32)
    u.mem_map(0x400000,(p.OPTIONAL_HEADER.SizeOfImage+4095)&~4095)
    u.mem_write(0x400000,p.get_memory_mapped_image())
    if crc_body_reference:
        # Emulator-only reference: bypass all diagnostic logs, retain original CRC body.
        code=bytes.fromhex('8bf18b7c240c')
        code+=b'\xe9'+struct.pack('<i',0x4ca501-(0x4ca437+len(code)+5))
        u.mem_write(0x4ca437,code)
    u.mem_map(0x20000000,0x10000);u.mem_map(0x30000000,0x10000)
    factory,product,owner,vt,stack,stop,crc=0x20001000,0x20002000,0x20003000,0x20004000,0x30008000,0x2000f000,0x20005000
    def w(a,v):u.mem_write(a,struct.pack('<I',v))
    def r(a):return struct.unpack('<I',bytes(u.mem_read(a,4)))[0]
    for obj in (factory,product,owner):w(obj+4,vt)
    w(product,vt);w(vt+0x10,0x20006000);w(vt+0x2c,0x20006010);w(vt+0x40,0x20006020)
    w(factory+0x58,product if linked else 0);w(factory+0x6c,owner)
    for offset,value in ((0x50,2),(0x60,10),(0x64,20),(0x68,30)):w(factory+offset,value)
    u.mem_write(factory+0x70,b'\x01');u.mem_write(factory+0x5d,b'\x01')
    w(factory+0x10,123);u.mem_write(factory+0x20,b'\x01')
    w(crc,0x12345678);w(crc+4,pending);w(crc+8,0x00332211)
    w(stack,stop);w(stack+4,crc)
    saved={UC_X86_REG_EBX:0x11223344,UC_X86_REG_EBP:0x22334455,
           UC_X86_REG_ESI:0x33445566,UC_X86_REG_EDI:0x44556677}
    for reg,value in saved.items():u.reg_write(reg,value)
    u.reg_write(UC_X86_REG_ESP,stack);u.reg_write(UC_X86_REG_ECX,factory)
    crc_calls=[];logs=[];virtual_calls=[]
    def hook(cpu,pc,size,data):
        if pc not in (0x4068e0,0x410410,0x4a1ca0,0x4a1d50,0x20006000,0x20006010,0x20006020):return
        sp=cpu.reg_read(UC_X86_REG_ESP);ecx=cpu.reg_read(UC_X86_REG_ECX)
        cleanup=0;value=1
        if pc==0x4068e0:logs.append([r(sp+4),r(sp+8)])
        elif pc in (0x410410,0x4a1ca0,0x4a1d50):
            arg=r(sp+4);cleanup=4
            if pc==0x4a1ca0:arg&=255  # byte argument; upper pushed bits are unspecified
            crc_calls.append([hex(pc),ecx,arg])
            if real_crc:return  # observe without replacing the actual method
        else:
            if pc==0x20006000:
                cleanup=4;arg=r(sp+4);value={factory+4:101,product+4:202,owner+4:303}[arg]
            else:value=7 if pc==0x20006010 else 42
            virtual_calls.append(hex(pc))
        cpu.reg_write(UC_X86_REG_EAX,value)
        cpu.reg_write(UC_X86_REG_ECX,0xdeadbeef);cpu.reg_write(UC_X86_REG_EDX,0xdeadbeef)
        cpu.reg_write(UC_X86_REG_EIP,r(sp));cpu.reg_write(UC_X86_REG_ESP,sp+4+cleanup)
    u.hook_add(UC_HOOK_CODE,hook)
    u.emu_start(0x4ca430,stop,count=20000)
    assert u.reg_read(UC_X86_REG_EIP)==stop
    assert u.reg_read(UC_X86_REG_ESP)==stack+8
    assert all(u.reg_read(reg)==value for reg,value in saved.items())
    expected=([123] if real_crc else [])+[10,20]+([202] if linked else [])+[30,303]
    assert [c[2] for c in crc_calls if c[0]=='0x4a1d50']==expected
    assert [c[2] for c in crc_calls if c[0]=='0x4a1ca0']==([1] if real_crc else [])+[1,1]
    assert crc_calls[0]==['0x410410',factory,crc]
    return dict(crc_calls=crc_calls,logs=logs,virtual_calls=virtual_calls,returned=True,
                crc_memory=bytes(u.mem_read(crc,16)).hex())


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('candidate',type=Path);parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    if args.output.exists():parser.error('Output exists')
    meta=json.loads(args.candidate.with_suffix('.exe.json').read_text())
    assert hashlib.sha256(Path('gamemd.exe').read_bytes()).hexdigest()==meta['input_sha256']
    assert hashlib.sha256(args.candidate.read_bytes()).hexdigest()==meta['candidate_sha256']
    baseline=execute(Path('gamemd.exe'),True)
    linked=execute(args.candidate,True);null=execute(args.candidate,False)
    assert baseline==linked
    arithmetic=[]
    for pending in range(4):
        original_real=execute(Path('gamemd.exe'),True,True,pending)
        linked_real=execute(args.candidate,True,True,pending)
        null_real=execute(args.candidate,False,True,pending)
        null_reference=execute(Path('gamemd.exe'),False,True,pending,True)
        assert original_real==linked_real
        assert null_real['crc_memory']==null_reference['crc_memory']
        assert null_real['crc_calls']==null_reference['crc_calls']
        arithmetic.append(dict(pending=pending,linked_crc_memory=linked_real['crc_memory'],
                               null_crc_memory=null_real['crc_memory'],linked_matches_original=True,
                               null_matches_emulator_only_crc_body_reference=True))
    result=dict(candidate_sha256=meta['candidate_sha256'],linked=linked,null=null,
        real_crc_cases=arithmetic,
        limitations=['Entire 004CA430..004CA572 body executes; base CRC, byte/DWORD CRC methods, identity virtual calls and logger are substitutes.',
                     'Additional real_crc_cases execute actual base CRC and byte/DWORD CRC routines/table; logger and identity methods remain substitutes.',
                     'CRC memory includes pending bytes; it is not a finalized main simulation CRC. Null original faults, so no unmodified-null equality claim.',
                     'No full SYNC writer, real mismatch, invalid owner pointer or multiplayer validation.'])
    with args.output.open('x',encoding='utf-8') as stream:json.dump(result,stream,indent=2)
    print(args.output)


if __name__=='__main__':main()
