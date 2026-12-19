"""Original sorted relocation merge core; excludes sorting and error handling."""
import hashlib
import json
import struct
from pathlib import Path
import pefile
from unicorn import Uc,UC_ARCH_X86,UC_MODE_32
from unicorn.x86_const import UC_X86_REG_ESI,UC_X86_REG_ESP,UC_X86_REG_EIP
from export_infantry_pe_evidence import EXPECTED_SHA256


def main():
    output=Path('log/gamemd_anim_owner_resolution_probe_20261111.json')
    if output.exists():raise FileExistsError(output)
    raw=Path('gamemd.exe').read_bytes();digest=hashlib.sha256(raw).hexdigest()
    assert digest==EXPECTED_SHA256
    pe=pefile.PE(data=raw,fast_load=True);mapped=pe.get_memory_mapped_image();cases=[]
    fixtures=[('single',[10],[(10,0x21000000)]),
              ('shared_owner',[10,10,10],[(10,0x21000000)]),
              ('skip_unused_mapping',[20],[(10,0x21000000),(20,0x22000000)]),
              ('multiple_with_gap',[10,10,30],[(10,0x21000000),(20,0x22000000),(30,0x23000000)])]
    for name,requests,mappings in fixtures:
        u=Uc(UC_ARCH_X86,UC_MODE_32);base=pe.OPTIONAL_HEADER.ImageBase
        u.mem_map(base,(max(len(mapped),pe.OPTIONAL_HEADER.SizeOfImage)+4095)&~4095);u.mem_write(base,mapped)
        manager,old,new,fields,sp=0x20000000,0x20002000,0x20004000,0x20006000,0x30008000
        u.mem_map(manager,0x10000);u.mem_map(0x30000000,0x10000)
        def w(a,v):u.mem_write(a,struct.pack('<I',v))
        def r(a):return struct.unpack('<I',bytes(u.mem_read(a,4)))[0]
        w(manager+8,old);w(manager+0x14,len(requests));w(manager+0x20,new);w(manager+0x2C,len(mappings))
        for i,key in enumerate(requests):w(old+8*i,key);w(old+8*i+4,fields+4*i)
        for i,(key,value)in enumerate(mappings):w(new+8*i,key);w(new+8*i+4,value)
        u.reg_write(UC_X86_REG_ESI,manager);u.reg_write(UC_X86_REG_ESP,sp)
        u.emu_start(0x6CF395,0x6CF3E9,timeout=1000000,count=1000)
        assert u.reg_read(UC_X86_REG_EIP)==0x6CF3E9
        actual=[r(fields+4*i)for i in range(len(requests))]
        expected=[dict(mappings)[key]for key in requests]
        assert actual==expected and u.reg_read(UC_X86_REG_ESP)==sp-12
        cases.append(dict(name=name,requests=requests,mappings=mappings,resolved=actual,passed=True))
    with output.open('x',encoding='utf-8')as f:
        json.dump(dict(binary_sha256=digest,passed=len(cases),cases=cases,
                       limitations=['Only original merge core executes, no stubs; input tables already sorted and all requested keys present.',
                                    'Synthetic field addresses/new values; no dereference of reconstructed game objects.',
                                    'Sorting, container reset, missing mappings, complete Load and actual save files untested.']),f,indent=2)
    print(json.dumps(dict(output=str(output),passed=len(cases))))


if __name__=='__main__':main()
