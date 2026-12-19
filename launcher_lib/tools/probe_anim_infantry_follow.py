"""Original Anim coordinate getter with real Infantry owner getter; no stubs."""
import hashlib
import json
import struct
from pathlib import Path
import pefile
from unicorn import Uc,UC_ARCH_X86,UC_MODE_32
from unicorn.x86_const import UC_X86_REG_ECX,UC_X86_REG_ESP,UC_X86_REG_EIP,UC_X86_REG_EAX
from export_infantry_pe_evidence import EXPECTED_SHA256


def main():
    output=Path('log/gamemd_anim_infantry_follow_probe_20261111.json')
    if output.exists():raise FileExistsError(output)
    raw=Path('gamemd.exe').read_bytes();digest=hashlib.sha256(raw).hexdigest()
    assert digest==EXPECTED_SHA256
    pe=pefile.PE(data=raw,fast_load=True);mapped=pe.get_memory_mapped_image();cases=[]
    for bound,offset in [(False,(10,20,30)),(True,(0,0,0)),(True,(10,-20,30)),(True,(-10,20,-30))]:
        u=Uc(UC_ARCH_X86,UC_MODE_32);base=pe.OPTIONAL_HEADER.ImageBase
        u.mem_map(base,(max(len(mapped),pe.OPTIONAL_HEADER.SizeOfImage)+4095)&~4095);u.mem_write(base,mapped)
        anim,owner,result,sp,stop=0x20000000,0x20002000,0x20004000,0x30008000,0x3000F000
        u.mem_map(anim,0x10000);u.mem_map(0x30000000,0x10000)
        def w(a,v):u.mem_write(a,struct.pack('<I',v&0xFFFFFFFF))
        def coord(a,values):u.mem_write(a,struct.pack('<iii',*values))
        w(anim,0x7E3354);w(owner,0x7EB058);w(anim+0xCC,owner if bound else 0);coord(anim+0x9C,offset)
        observations=[]
        for xyz in [(100,200,0),(400,500,256),(700,800,512)]:
            coord(owner+0x9C,xyz);w(sp,stop);w(sp+4,result)
            u.reg_write(UC_X86_REG_ECX,anim);u.reg_write(UC_X86_REG_ESP,sp)
            u.emu_start(0x422BE0,stop,timeout=1000000,count=500)
            actual=list(struct.unpack('<iii',bytes(u.mem_read(result,12))))
            expected=[a+b for a,b in zip(xyz,offset)] if bound else list(offset)
            assert actual==expected
            assert u.reg_read(UC_X86_REG_EAX)==result and u.reg_read(UC_X86_REG_EIP)==stop
            assert u.reg_read(UC_X86_REG_ESP)==sp+8
            observations.append(dict(owner_coords=xyz,anim_world_coords=actual))
        cases.append(dict(bound=bound,offset=offset,observations=observations,passed=True))
    with output.open('x',encoding='utf-8')as f:
        json.dump(dict(binary_sha256=digest,passed=len(cases),cases=cases,
                       limitations=['Synthetic Anim/Infantry objects, manually initialized binding and coordinates.',
                                    'Original coordinate getters and real Infantry vtable execute, no stubs.',
                                    'Does not execute SetOwnerObject, constructor, rendering, invalidation, save or multiplayer.']),f,indent=2)
    print(json.dumps(dict(output=str(output),passed=len(cases))))


if __name__=='__main__':main()
