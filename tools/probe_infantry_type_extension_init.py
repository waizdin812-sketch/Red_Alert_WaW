"""Scoped extension initializer execution with explicit allocator/container stubs."""
import argparse, hashlib, json, struct
from pathlib import Path
import pefile
from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE
from unicorn.x86_const import *
from export_infantry_pe_evidence import EXPECTED_SHA256

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output',type=Path,required=True)
    a=p.parse_args()
    if a.output.exists(): p.error('Refusing overwrite')
    raw=Path('gamemd.exe').read_bytes()
    digest=hashlib.sha256(raw).hexdigest()
    assert digest==EXPECTED_SHA256
    pe=pefile.PE(data=raw,fast_load=True); image=pe.get_memory_mapped_image()
    cases=[]
    for fill in (0x55,0xaa):
        u=Uc(UC_ARCH_X86,UC_MODE_32); base=pe.OPTIONAL_HEADER.ImageBase
        u.mem_map(base,(max(len(image),pe.OPTIONAL_HEADER.SizeOfImage)+4095)&~4095)
        u.mem_write(base,image)
        obj,ext,stack=0x20000000,0x20002000,0x30000000
        u.mem_map(obj,0x10000);u.mem_map(stack,0x10000)
        u.mem_write(ext,bytes([fill])*0x1a0)
        def r(addr): return struct.unpack('<I',bytes(u.mem_read(addr,4)))[0]
        u.reg_write(UC_X86_REG_ESI,obj);u.reg_write(UC_X86_REG_EBX,0)
        u.reg_write(UC_X86_REG_ESP,stack+0x8000)
        trace=[];stubs=[]
        def hook(engine,addr,size,_):
            trace.append(hex(addr))
            if addr==0x711686: engine.emu_stop();return
            if addr not in (0x7c8e17,0x477be0,0x513940,0x477db0): return
            esp=engine.reg_read(UC_X86_REG_ESP)
            if addr==0x7c8e17:
                assert r(esp+4)==0x1a0
                result,pop=ext,0
            else: result,pop=engine.reg_read(UC_X86_REG_ECX),8
            stubs.append({'address':hex(addr),'this':hex(engine.reg_read(UC_X86_REG_ECX)),'argument_bytes':pop})
            engine.reg_write(UC_X86_REG_EAX,result)
            engine.reg_write(UC_X86_REG_EIP,r(esp))
            engine.reg_write(UC_X86_REG_ESP,esp+4+pop)
        u.hook_add(UC_HOOK_CODE,hook)
        u.emu_start(0xb95920,0x711686,timeout=1000000,count=2000)
        assert u.reg_read(UC_X86_REG_EIP)==0x711686
        actual={hex(off):bytes(u.mem_read(ext+off,1))[0] for off in (0xa4,0xa6,0xeb)}
        assert r(obj+0xa90)==ext and all(v==0 for v in actual.values())
        assert u.reg_read(UC_X86_REG_ESP)==stack+0x8000
        cases.append({'fill':fill,'pointer':hex(r(obj+0xa90)),'fields':actual,'passed':True,'trace':trace,'stubs':stubs})
    out={'binary_sha256':digest,'producer_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
         'cases':cases,'passed':len(cases),
         'limitations':['Starts at extension block B95920; ESI and zero EBX supplied from static caller evidence.',
                        'Allocator returns synthetic 0x1A0-byte block; three container constructors stubbed.',
                        'Does not prove full construction, allocation failure behavior, load reconstruction or gameplay.']}
    with a.output.open('x',encoding='utf-8') as f:json.dump(out,f,indent=2);f.write('\n')
    print(json.dumps({'output':str(a.output),'passed':len(cases),'fields':cases[0]['fields']}))
if __name__=='__main__':main()
