"""Synthetic CRC compare trampoline: record only unequal EDX/ESI values.
Kind7 raw slots: frame, kind, reserved0, localCRC, remoteCRC, eventAddress, eventFrame.
This is not a Factory record and must not be decoded as one.
"""
import hashlib
import json
import struct
from pathlib import Path
import pefile
from unicorn import Uc, UC_ARCH_X86, UC_MODE_32
from unicorn.x86_const import *
from prototype_factory_ring import payload
from probe_factory_ring_hooks import relative

def trampoline(address,writer):
    code=bytearray(b'\x3b\xd6')
    # Recompute the exact original CMP. Equal branch does not record.
    code+=relative(b'\x0f\x84',address+len(code),0x64C6F8)
    code+=b'\x9c\x60'
    code+=b'\x8d\x0c\x40\x81\xc1'+struct.pack('<I',0x8B4204)
    code+=b'\xff\x71\x03\x51\x56\x52\x6a\x00\x6a\x07'
    code+=b'\xff\x35'+struct.pack('<I',0xA8ED84)
    code+=relative(b'\xe8',address+len(code),writer)
    code+=b'\x83\xc4\x1c\x61\x9d'
    code+=relative(b'\xe9',address+len(code),0x64CC61)
    return bytes(code)

def main():
    raw=Path('gamemd.exe').read_bytes()
    digest=hashlib.sha256(raw).hexdigest()
    assert digest=='0dfbfdcb8404f5c43f8689c600f6231adf133399b7d7601d37dda26405a5edba'
    p=pefile.PE(data=raw)
    assert p.get_data(0x24C6F0,8)==bytes.fromhex('3bd60f8569050000')
    cases=[]
    for local,remote in ((0,0),(0x12345678,0x12345678),(0,1),(0xFFFFFFFF,0)):
        snapshots=[]
        target=0x64C6F8 if local==remote else 0x64CC61
        for patched in (False,True):
            u=Uc(UC_ARCH_X86,UC_MODE_32)
            u.mem_map(0x400000,(p.OPTIONAL_HEADER.SizeOfImage+4095)&~4095)
            u.mem_write(0x400000,p.get_memory_mapped_image())
            u.mem_map(0x20000000,0x20000)
            code,writer,header,records,sp=0x20000000,0x20001000,0x20002000,0x20003000,0x2001F000
            def w(a,v):u.mem_write(a,struct.pack('<I',v))
            regs=(UC_X86_REG_EAX,UC_X86_REG_EBX,UC_X86_REG_ECX,UC_X86_REG_EDX,UC_X86_REG_ESI,UC_X86_REG_EDI,UC_X86_REG_EBP,UC_X86_REG_ESP,UC_X86_REG_EFLAGS)
            for i,r in enumerate(regs[:-2]):u.reg_write(r,0x11110000+i)
            u.reg_write(UC_X86_REG_EAX,37)
            u.reg_write(UC_X86_REG_EDX,local)
            u.reg_write(UC_X86_REG_ESI,remote)
            u.reg_write(UC_X86_REG_ESP,sp)
            u.reg_write(UC_X86_REG_EFLAGS,0x603)
            event=0x8B4204+37*3
            w(event+3,2468);w(0xA8ED84,2500)
            if patched:
                u.mem_write(writer,payload(header,records,8))
                u.mem_write(code,trampoline(code,writer))
                u.mem_write(0x64C6F0,relative(b'\xe9',0x64C6F0,code)+b'\x90'*3)
            u.emu_start(0x64C6F0,target,count=300)
            assert u.reg_read(UC_X86_REG_EIP)==target
            snapshots.append([u.reg_read(r) for r in regs])
            if patched:
                h=struct.unpack('<III',bytes(u.mem_read(header,12)))
                assert h==((0,0,0) if local==remote else (1,1,1))
                if local!=remote:
                    row=struct.unpack('<8I',bytes(u.mem_read(records,32)))
                    assert row==(1,2500,7,0,local,remote,event,2468)
        assert snapshots[0]==snapshots[1]
        cases.append(dict(local_crc=local,remote_crc=remote,target=hex(target),recorded=local!=remote,passed=True))
    result=dict(sha256=digest,cases=cases,limitations=[
        'Synthetic comparator state; no actual network CRC divergence generated.',
        'No PE integration, dump call, event history or first-mismatch latch.',
        'Kind7 is a distinct CRC schema; existing Factory decoder must reject it until extended.',
        'Event frame copied; sender/type/delay and source-frame reconstruction not yet recorded.'])
    Path('log/re_crc_mismatch_ring_20261113.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(result))

if __name__=='__main__':main()
