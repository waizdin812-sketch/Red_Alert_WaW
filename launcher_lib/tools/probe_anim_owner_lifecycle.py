"""Original binding/rebinding/unbinding; only map notifications are no-op stubs."""
import hashlib
import json
import struct
from pathlib import Path
import pefile
from unicorn import Uc,UC_ARCH_X86,UC_MODE_32,UC_HOOK_CODE
from unicorn.x86_const import UC_X86_REG_ECX,UC_X86_REG_ESP,UC_X86_REG_EIP
from export_infantry_pe_evidence import EXPECTED_SHA256


def main():
    output=Path('log/gamemd_anim_owner_lifecycle_probe_20261111.json')
    if output.exists():raise FileExistsError(output)
    raw=Path('gamemd.exe').read_bytes();digest=hashlib.sha256(raw).hexdigest()
    assert digest==EXPECTED_SHA256
    pe=pefile.PE(data=raw,fast_load=True);mapped=pe.get_memory_mapped_image();cases=[]
    for shared in (False,True):
        u=Uc(UC_ARCH_X86,UC_MODE_32);base=pe.OPTIONAL_HEADER.ImageBase
        u.mem_map(base,(max(len(mapped),pe.OPTIONAL_HEADER.SizeOfImage)+4095)&~4095);u.mem_write(base,mapped)
        anim,a,b,other,vec,out=0x20000000,0x20002000,0x20004000,0x20006000,0x20008000,0x20009000
        sp,stop=0x30008000,0x3000F000
        u.mem_map(anim,0x10000);u.mem_map(0x30000000,0x10000)
        def w(addr,v):u.mem_write(addr,struct.pack('<I',v&0xFFFFFFFF))
        def r(addr):return struct.unpack('<I',bytes(u.mem_read(addr,4)))[0]
        def coord(addr,v):u.mem_write(addr,struct.pack('<iii',*v))
        def coords(addr):return list(struct.unpack('<iii',bytes(u.mem_read(addr,12))))
        def flag(obj):return bytes(u.mem_read(obj+0x84,1))[0]
        w(anim,0x7E3354);w(other,0x7E3354);w(a,0x7EB058);w(b,0x7EB058)
        coord(a+0x9C,(100,200,300));coord(b+0x9C,(500,600,700));coord(anim+0x9C,(110,220,330))
        u.mem_write(anim+0x74,b'\x01')
        w(vec,anim);w(vec+4,other);w(0xA8E9AC,vec);w(0xA8E9B8,2 if shared else 1)
        if shared:w(other+0xCC,a);u.mem_write(a+0x84,b'\x01')
        stubs=[]
        def hook(engine,address,size,_):
            if address in (0x4A9770,0x4A9720):
                esp=engine.reg_read(UC_X86_REG_ESP)
                stubs.append(dict(address=hex(address),argument=hex(r(esp+4))))
                engine.reg_write(UC_X86_REG_EIP,r(esp));engine.reg_write(UC_X86_REG_ESP,esp+8)
        u.hook_add(UC_HOOK_CODE,hook)
        def call(entry,arg):
            w(sp,stop);w(sp+4,arg);u.reg_write(UC_X86_REG_ECX,anim);u.reg_write(UC_X86_REG_ESP,sp)
            u.emu_start(entry,stop,timeout=1000000,count=3000)
            assert u.reg_read(UC_X86_REG_EIP)==stop and u.reg_read(UC_X86_REG_ESP)==sp+8
        def world():call(0x422BE0,out);return coords(out)
        call(0x424B50,a)
        assert r(anim+0xCC)==a and coords(anim+0x9C)==[10,20,30] and flag(a)==1
        coord(a+0x9C,(150,250,350));assert world()==[160,270,380]
        call(0x424B50,b)
        assert r(anim+0xCC)==b and world()==[160,270,380]
        assert coords(anim+0x9C)==[-340,-330,-320]
        assert flag(a)==int(shared) and flag(b)==1
        after_rebind=dict(offset=coords(anim+0x9C),owner_a_flag=flag(a),owner_b_flag=flag(b))
        coord(b+0x9C,(600,700,800));assert world()==[260,370,480]
        call(0x424B50,0)
        assert r(anim+0xCC)==0 and world()==[260,370,480] and flag(b)==0
        assert flag(a)==int(shared)
        cases.append(dict(shared=shared,after_rebind=after_rebind,detached_world=world(),map_stubs=stubs,passed=True))
    with output.open('x',encoding='utf-8')as f:
        json.dump(dict(binary_sha256=digest,passed=len(cases),cases=cases,
                       limitations=['Synthetic objects/list; full original binding function and coordinate methods execute.',
                                    'Map remove/add notifications 4A9770/4A9720 are explicit no-op stubs; map/occupation effects untested.',
                                    'Actual Infantry +17C points to one-instruction RET 5F43C0, executed unchanged.',
                                    'No constructor, death invalidation broadcast, rendering, save or game validation.']),f,indent=2)
    print(json.dumps(dict(output=str(output),passed=len(cases))))


if __name__=='__main__':main()
