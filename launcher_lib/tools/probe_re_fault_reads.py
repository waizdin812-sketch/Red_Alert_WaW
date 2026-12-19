"""Reproduce two recorded invalid reads in isolated current-PE slices."""
import argparse,hashlib,json,struct
from pathlib import Path
import pefile
from unicorn import Uc,UcError,UC_ARCH_X86,UC_MODE_32,UC_HOOK_MEM_INVALID
from unicorn.x86_const import UC_X86_REG_ESI,UC_X86_REG_EBP,UC_X86_REG_EBX,UC_X86_REG_ESP,UC_X86_REG_EIP
from export_infantry_pe_evidence import EXPECTED_SHA256

def main():
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if a.output.exists():p.error('Refusing overwrite')
    raw=Path('gamemd.exe').read_bytes();digest=hashlib.sha256(raw).hexdigest();assert digest==EXPECTED_SHA256
    pe=pefile.PE(data=raw,fast_load=True);image=pe.get_memory_mapped_image();rows=[]
    for name,entry,end,offset,value,fault in [('factory_null',0x4ca452,0x4ca45a,0x58,0,(0x4ca458,0)),('case48_small_pointer',0x4f5e53,0x4f5e66,0x34,0x21,(0x4f5e5a,0xe1)),('case48_null_skips',0x4f5e53,0x4f5e66,0x34,0,None),('case48_valid_pointer',0x4f5e53,0x4f5e66,0x34,0x20018000,None)]:
        u=Uc(UC_ARCH_X86,UC_MODE_32);base=pe.OPTIONAL_HEADER.ImageBase
        u.mem_map(base,(max(len(image),pe.OPTIONAL_HEADER.SizeOfImage)+4095)&~4095);u.mem_write(base,image)
        obj=0x20000000;u.mem_map(obj,0x20000);u.mem_map(0x30000000,0x10000)
        u.mem_write(obj+offset,struct.pack('<I',value));u.mem_write(0x200180c0,struct.pack('<I',0x12345678))
        u.reg_write(UC_X86_REG_ESI,obj);u.reg_write(UC_X86_REG_EBP,obj);u.reg_write(UC_X86_REG_EBX,0);u.reg_write(UC_X86_REG_ESP,0x30008000)
        invalid=[]
        def on_invalid(engine,access,address,size,val,data):
            invalid.append({'eip':hex(engine.reg_read(UC_X86_REG_EIP)),'address':hex(address),'size':size,'access':access});return False
        u.hook_add(UC_HOOK_MEM_INVALID,on_invalid)
        error=None
        try:u.emu_start(entry,end,count=30)
        except UcError as e:error=str(e)
        if fault:assert len(invalid)==1 and invalid[0]['eip']==hex(fault[0]) and invalid[0]['address']==hex(fault[1])
        else:assert not invalid and error is None and u.reg_read(UC_X86_REG_EIP)==end
        written=struct.unpack('<I',bytes(u.mem_read(obj+0x16054,4)))[0]
        if name=='case48_valid_pointer':assert written==0x12345678
        rows.append({'name':name,'entry':hex(entry),'field':hex(offset),'value':hex(value),'invalid_reads':invalid,'error':error,'written_16054':written,'passed':True})
    with a.output.open('x',encoding='utf-8') as f:json.dump({'binary_sha256':digest,'producer_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'cases':rows,'limitations':['Synthetic object fields; reproduces immediate fault only.','Does not identify original writer or prove incident timeline.','No executable patch or real game execution.']},f,indent=2)
    print(json.dumps({'passed':len(rows),'output':str(a.output)}))
if __name__=='__main__':main()
