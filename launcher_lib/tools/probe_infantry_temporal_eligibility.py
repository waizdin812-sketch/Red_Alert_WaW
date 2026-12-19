"""Run actual Temporal eligibility against Infantry, no callback stubs."""
import hashlib,json,struct
from pathlib import Path
import pefile
from unicorn import Uc,UC_ARCH_X86,UC_MODE_32,UC_HOOK_CODE
from unicorn.x86_const import UC_X86_REG_EAX,UC_X86_REG_ECX,UC_X86_REG_ESP,UC_X86_REG_EIP
from export_infantry_pe_evidence import EXPECTED_SHA256

def main():
    out=Path('log/gamemd_infantry_temporal_eligibility_20261111.json')
    if out.exists(): raise FileExistsError(out)
    raw=Path('gamemd.exe').read_bytes(); digest=hashlib.sha256(raw).hexdigest()
    assert digest==EXPECTED_SHA256
    pe=pefile.PE(data=raw); image=pe.get_memory_mapped_image(); rows=[]
    cases=[('null',True,1,100,60,110,0,False),('type_disabled',False,0,100,0,110,0,False),('unprotected',False,1,100,0,110,0,True),('protected',False,1,100,60,110,0,False),('force_flag',False,1,100,60,110,1,False),('last_tick',False,1,100,60,159,0,False),('expired',False,1,100,60,160,0,True),('stopped_positive',False,1,-1,10,110,0,False)]
    for name,null,enabled,start,duration,now,force,expected in cases:
        u=Uc(UC_ARCH_X86,UC_MODE_32); base=pe.OPTIONAL_HEADER.ImageBase
        u.mem_map(base,(max(len(image),pe.OPTIONAL_HEADER.SizeOfImage)+4095)&~4095);u.mem_write(base,image)
        obj,typ,effect,sp,stop=0x20000000,0x20002000,0x20005000,0x30008000,0x3000f000
        u.mem_map(obj,0x10000);u.mem_map(0x30000000,0x10000)
        def w(a,v):u.mem_write(a,struct.pack('<I',v&0xffffffff))
        w(obj,0x7EB058);w(obj+0x6c0,typ);u.mem_write(typ+0xd3a,bytes([enabled]))
        w(obj+0x18c,start);w(obj+0x194,duration);w(obj+0x1c4,force);w(0xa8ed84,now)
        w(sp,stop);w(sp+4,0 if null else obj)
        u.reg_write(UC_X86_REG_ESP,sp);u.reg_write(UC_X86_REG_ECX,effect)
        trace=[]
        u.hook_add(UC_HOOK_CODE,lambda engine,address,size,data:trace.append(hex(address)))
        u.emu_start(0x71AE50,stop,count=2000,timeout=1000000)
        result=bool(u.reg_read(UC_X86_REG_EAX)&255)
        assert u.reg_read(UC_X86_REG_EIP)==stop and u.reg_read(UC_X86_REG_ESP)==sp+8
        assert result==expected,(name,result,expected)
        rows.append(dict(name=name,eligible=result,expected=expected,type_flag=enabled,timer=[start,duration,now],force=force,trace=trace,passed=True))
    with out.open('x',encoding='utf-8') as f:json.dump(dict(binary_sha256=digest,cases=rows,stubs=[],limitations=['Synthetic Infantry/type/timer inputs; entire eligibility routine executes with real Infantry virtual dispatch.','No full effect application, actual timer acquisition, game, save or multiplayer validation.']),f,indent=2)
    print(json.dumps(dict(output=str(out),passed=len(rows))))
if __name__=='__main__':main()
