"""Emulate shipped hook vs original CALL; mock only type getter and missing INI key."""
import hashlib, json, random, struct
from pathlib import Path
import pefile
from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE
from unicorn.x86_const import *
ROOT = Path(__file__).resolve().parents[4]
binary = (ROOT / 'gamemd.exe').read_bytes()
pe = pefile.PE(data=binary)
image = pe.get_memory_mapped_image()
regs = [UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDX, UC_X86_REG_ESI, UC_X86_REG_EDI, UC_X86_REG_EBP, UC_X86_REG_ESP, UC_X86_REG_EFLAGS]
factory, transport, vtable, typ, ini = [0x3000000 + i*0x1000 for i in range(5)]
def run(seed, patched):
    u=Uc(UC_ARCH_X86,UC_MODE_32);u.mem_map(0x400000,(len(image)+4095)//4096*4096);u.mem_write(0x400000,image)
    u.mem_map(0x2000000,0x10000);u.mem_map(0x3000000,0x10000)
    def wr(a,v):u.mem_write(a,struct.pack('<I',v))
    def rd(a):return struct.unpack('<I',u.mem_read(a,4))[0]
    r=random.Random(seed)
    for reg in regs[:-2]:u.reg_write(reg,r.getrandbits(32))
    u.reg_write(UC_X86_REG_ESP,0x2008000);u.reg_write(UC_X86_REG_EFLAGS,0x202)
    u.reg_write(UC_X86_REG_ECX,factory);u.reg_write(UC_X86_REG_EBX,factory);u.reg_write(UC_X86_REG_ESI,transport)
    wr(factory+0x58,transport);wr(factory+0x24,54);wr(factory+0x50,seed%8)
    wr(transport,vtable);wr(transport+0x21c,0x3005000);wr(vtable+0x84,0x3006000)
    wr(0x887048,ini);wr(ini,0x7e1af4)
    u.mem_write(typ+0x24,b'TEST_UNIT\0');u.mem_write(0x3006000,b'\xc3')
    if not patched:u.mem_write(0x4fb64b,bytes.fromhex('e8 50 eb fc ff'))
    calls={'completed':0,'get_type':0,'ini_missing':0}
    def ret(cleanup,result):
        sp=u.reg_read(UC_X86_REG_ESP);dest=rd(sp);u.reg_write(UC_X86_REG_ESP,sp+4+cleanup);u.reg_write(UC_X86_REG_EAX,result);u.reg_write(UC_X86_REG_EIP,dest)
    def hook(uc,a,size,data):
        if a==0x4ca1a0:calls['completed']+=1
        elif a==0x3006000:calls['get_type']+=1;ret(0,typ)
        elif a==0x528a10:
            calls['ini_missing']+=1
            sp=u.reg_read(UC_X86_REG_ESP)
            assert bytes(u.mem_read(rd(sp+8),9))==b'AutoLoad\0'
            u.mem_write(rd(sp+16),b'\0')
            u.reg_write(UC_X86_REG_ECX,0x12345678);u.reg_write(UC_X86_REG_EDX,0x76543210)
            u.reg_write(UC_X86_REG_EFLAGS,0x246);ret(20,0)
    u.hook_add(UC_HOOK_CODE,hook)
    u.emu_start(0x4fb64b,0x4fb650,count=2000)
    assert u.reg_read(UC_X86_REG_EIP)==0x4fb650
    return [u.reg_read(x) for x in regs],bytes(u.mem_read(factory,0x74)),calls
for seed in range(64):
    original=run(seed,False);patched=run(seed,True)
    assert original[:2]==patched[:2],seed
    assert patched[2]=={'completed':1,'get_type':1,'ini_missing':1}
result={'sha256':hashlib.sha256(binary).hexdigest(),'cases':64,'registers_flags_stack_and_factory_match':True,'original_completed_called_once':True,'limitation':'Controlled x86 emulation; type getter and missing-key INI reader mocked. Not a live multiplayer reproduction or full INI-reader side-effect proof.'}
print(json.dumps(result,indent=2))
(Path(__file__).parent/'autoload_disabled_result.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
