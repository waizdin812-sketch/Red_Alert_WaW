"""Original fixed-position light constructor/update, preallocated synthetic list."""
import hashlib
import json
import struct
from pathlib import Path
import pefile
from unicorn import Uc, UC_ARCH_X86, UC_MODE_32
from unicorn.x86_const import UC_X86_REG_ECX, UC_X86_REG_ESP, UC_X86_REG_EIP
from export_infantry_pe_evidence import EXPECTED_SHA256


def main():
    output=Path('log/gamemd_shield_hit_light_probe_20261111.json')
    if output.exists(): raise FileExistsError(output)
    raw=Path('gamemd.exe').read_bytes(); digest=hashlib.sha256(raw).hexdigest()
    assert digest==EXPECTED_SHA256
    pe=pefile.PE(data=raw,fast_load=True); mapped=pe.get_memory_mapped_image()
    cases=[]
    for xyz,size in [((100,200,300),21),((400,500,600),63)]:
        u=Uc(UC_ARCH_X86,UC_MODE_32); base=pe.OPTIONAL_HEADER.ImageBase
        u.mem_map(base,(max(len(mapped),pe.OPTIONAL_HEADER.SizeOfImage)+4095)&~4095)
        u.mem_write(base,mapped)
        obj,vec,sp,stop=0x20000000,0x20002000,0x30008000,0x3000F000
        u.mem_map(obj,0x10000);u.mem_map(0x30000000,0x10000)
        def w(a,v):u.mem_write(a,struct.pack('<I',v&0xFFFFFFFF))
        def r(a):return struct.unpack('<I',bytes(u.mem_read(a,4)))[0]
        u.mem_write(obj,b'\xA5'*24)
        w(0xAC167C,vec);w(0xAC1680,8);w(0xAC1688,0)
        w(sp,stop)
        for i,v in enumerate((*xyz,size)):w(sp+4+4*i,v)
        u.reg_write(UC_X86_REG_ECX,obj);u.reg_write(UC_X86_REG_ESP,sp)
        u.emu_start(0x5FF250,stop,timeout=1000000,count=500)
        initial=[r(obj+4*i) for i in range(6)]
        assert initial==[*xyz,0,size,0]
        assert r(0xAC1688)==1 and r(vec)==obj
        updates=[]
        for tick in range(1,11):
            w(sp,stop);u.reg_write(UC_X86_REG_ECX,obj);u.reg_write(UC_X86_REG_ESP,sp)
            end=stop if tick<10 else 0x5FF334
            u.emu_start(0x5FF320,end,timeout=1000000,count=500)
            assert u.reg_read(UC_X86_REG_EIP)==end
            assert [r(obj+4*i) for i in range(3)]==list(xyz)
            assert r(obj+0xC)==tick*8 and r(obj+0x10)==size
            updates.append(dict(tick=tick,radius=r(obj+0xC),reached_cleanup_branch=tick==10))
        cases.append(dict(coords=xyz,size=size,initial=initial,updates=updates,passed=True))
    with output.open('x',encoding='utf-8')as f:
        json.dump(dict(binary_sha256=digest,passed=len(cases),cases=cases,
                       limitations=['Synthetic object and preallocated global list; no allocation/growth exercised.',
                                    'Original constructor and first nine full Update calls execute without stubs.',
                                    'Tenth update stops before removal/free branch; cleanup and rendering not executed.',
                                    'No real game or unit-following effect validation.']),f,indent=2)
    print(json.dumps(dict(output=str(output),passed=len(cases))))


if __name__=='__main__':main()
