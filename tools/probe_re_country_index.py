"""Test unnormalised slot indexes at the recorded constructor caller."""
import argparse,hashlib,json,struct
from pathlib import Path
import pefile
from unicorn import Uc,UC_ARCH_X86,UC_MODE_32,UC_HOOK_CODE
from unicorn.x86_const import *
from export_infantry_pe_evidence import EXPECTED_SHA256

def main():
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if a.output.exists():p.error('Refusing overwrite')
    raw=Path('gamemd.exe').read_bytes();sha=hashlib.sha256(raw).hexdigest();assert sha==EXPECTED_SHA256
    pe=pefile.PE(data=raw,fast_load=True);image=pe.get_memory_mapped_image();cases=[]
    for index in (-3,-2,-1,0,1,99):
        u=Uc(UC_ARCH_X86,UC_MODE_32);base=pe.OPTIONAL_HEADER.ImageBase
        u.mem_map(base,(max(len(image),pe.OPTIONAL_HEADER.SizeOfImage)+4095)&~4095);u.mem_write(base,image)
        u.mem_map(0x20000000,0x10000);u.mem_map(0x30000000,0x10000)
        def w(addr,val):u.mem_write(addr,struct.pack('<I',val&0xffffffff))
        def r(addr):return struct.unpack('<I',bytes(u.mem_read(addr,4)))[0]
        array=0x20001000;w(0xa83c9c,array);w(0xa83ca8,2)
        w(0xa8b29c,index);w(array+index*4,0x21 if index==-2 else 0x20005000)
        u.reg_write(UC_X86_REG_EBX,0xa8b29c);u.reg_write(UC_X86_REG_ESP,0x30008000)
        trace=[]
        def hook(engine,addr,size,data):
            trace.append(hex(addr))
            if addr in (0x68819d,0x6882c2):engine.emu_stop()
            if addr==0x7c8e17:
                esp=engine.reg_read(UC_X86_REG_ESP);assert r(esp+4)==0x16160
                engine.reg_write(UC_X86_REG_EAX,0x20006000);engine.reg_write(UC_X86_REG_EIP,r(esp));engine.reg_write(UC_X86_REG_ESP,esp+4)
        u.hook_add(UC_HOOK_CODE,hook);u.emu_start(0x688167,0x6882cc,count=100)
        end=u.reg_read(UC_X86_REG_EIP);skipped=index in (-1,-3)
        assert end==(0x6882c2 if skipped else 0x68819d)
        value=None if skipped else u.reg_read(UC_X86_REG_ECX)
        if not skipped:assert value==(0x21 if index==-2 else 0x20005000)
        cases.append({'index':index,'skipped':skipped,'selected_value':value,'selected_address':None if skipped else hex(array+index*4),'trace':trace,'passed':True})
    with a.output.open('x',encoding='utf-8') as f:json.dump({'binary_sha256':sha,'producer_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'cases':cases,'limitations':['Synthetic slot and array; allocator stubbed.','Starts after outer slot loop gate; upstream normalization not tested.','The value 0x21 before array is intentionally seeded, not observed incident memory.','No claim actual incident used index -2; fault-time EDI is not original slot index.']},f,indent=2)
    print(json.dumps({'passed':len(cases),'output':str(a.output)}))
if __name__=='__main__':main()
