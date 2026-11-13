"""Original load relocation registration with synthetic preallocated table."""
import hashlib
import json
import struct
from pathlib import Path
import pefile
from unicorn import Uc,UC_ARCH_X86,UC_MODE_32
from unicorn.x86_const import UC_X86_REG_ESP,UC_X86_REG_EIP,UC_X86_REG_EAX
from export_infantry_pe_evidence import EXPECTED_SHA256


def main():
    output=Path('log/gamemd_anim_owner_load_registration_probe_20261111.json')
    if output.exists():raise FileExistsError(output)
    raw=Path('gamemd.exe').read_bytes();digest=hashlib.sha256(raw).hexdigest()
    assert digest==EXPECTED_SHA256
    pe=pefile.PE(data=raw,fast_load=True);mapped=pe.get_memory_mapped_image();cases=[]
    for old in (0,0x12345678):
        u=Uc(UC_ARCH_X86,UC_MODE_32);base=pe.OPTIONAL_HEADER.ImageBase
        u.mem_map(base,(max(len(mapped),pe.OPTIONAL_HEADER.SizeOfImage)+4095)&~4095);u.mem_write(base,mapped)
        anim,manager,records,sp,stop=0x20000000,0x20002000,0x20004000,0x30008000,0x3000F000
        u.mem_map(anim,0x10000);u.mem_map(0x30000000,0x10000)
        def w(a,v):u.mem_write(a,struct.pack('<I',v))
        def r(a):return struct.unpack('<I',bytes(u.mem_read(a,4)))[0]
        w(anim+0xCC,old);w(manager+8,records);w(manager+0xC,8);w(manager+0x14,0)
        w(sp,stop);w(sp+4,manager);w(sp+8,anim+0xCC);u.reg_write(UC_X86_REG_ESP,sp)
        u.emu_start(0x6CF240,stop,timeout=1000000,count=500)
        assert u.reg_read(UC_X86_REG_EIP)==stop and u.reg_read(UC_X86_REG_ESP)==sp+12
        assert u.reg_read(UC_X86_REG_EAX)==0 and r(anim+0xCC)==0
        assert r(manager+0x14)==int(old!=0)
        record=[r(records),r(records+4)] if old else []
        assert record==([old,anim+0xCC] if old else [])
        cases.append(dict(saved_owner=hex(old),owner_after=0,record=record,passed=True))
    with output.open('x',encoding='utf-8')as f:
        json.dump(dict(binary_sha256=digest,passed=len(cases),cases=cases,
                       limitations=['Synthetic preallocated relocation manager, no stubs; only original registration helper executes.',
                                    'Final reference resolution, complete Load, actual save files and gameplay untested.']),f,indent=2)
    print(json.dumps(dict(output=str(output),passed=len(cases))))


if __name__=='__main__':main()
