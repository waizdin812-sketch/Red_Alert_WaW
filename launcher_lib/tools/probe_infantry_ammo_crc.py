"""Execute original Techno CRC ammo/timer region, no stubs or parent CRC."""
import hashlib
import json
import struct
from pathlib import Path
import pefile
from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE
from unicorn.x86_const import UC_X86_REG_ESI, UC_X86_REG_EDI, UC_X86_REG_ESP, UC_X86_REG_EIP
from export_infantry_pe_evidence import EXPECTED_SHA256


def main():
    output = Path('log/gamemd_infantry_ammo_crc_probe_20261111.json')
    if output.exists(): raise FileExistsError(output)
    raw = Path('gamemd.exe').read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    assert digest == EXPECTED_SHA256
    pe = pefile.PE(data=raw, fast_load=True)
    mapped = pe.get_memory_mapped_image()
    cases = []
    for ammo, start, duration, remaining in [(3,90,20,10),(3,95,15,10),(4,90,20,10),
                                              (3,90,10,0),(3,80,10,0),(3,-1,0,0),
                                              (3,-1,20,20),(-1,90,20,10)]:
        u = Uc(UC_ARCH_X86, UC_MODE_32)
        base = pe.OPTIONAL_HEADER.ImageBase
        u.mem_map(base, (max(len(mapped), pe.OPTIONAL_HEADER.SizeOfImage)+4095)&~4095)
        u.mem_write(base, mapped)
        obj, crc, sp = 0x20000000, 0x20002000, 0x30008000
        u.mem_map(obj, 0x10000); u.mem_map(0x30000000, 0x10000)
        def w(a, v): u.mem_write(a, struct.pack('<I', v&0xFFFFFFFF))
        def r(a): return struct.unpack('<I', bytes(u.mem_read(a,4)))[0]
        w(0xA8ED84,100); w(obj+0x2FC,ammo); w(obj+0x1FC,start); w(obj+0x204,duration)
        u.reg_write(UC_X86_REG_ESI,obj); u.reg_write(UC_X86_REG_EDI,crc); u.reg_write(UC_X86_REG_ESP,sp)
        inputs=[]
        def hook(engine,address,size,_):
            if address==0x4A1D50: inputs.append(r(engine.reg_read(UC_X86_REG_ESP)+4))
        u.hook_add(UC_HOOK_CODE,hook)
        u.emu_start(0x70C38D,0x70C3C6,timeout=1000000,count=2000)
        assert inputs==[ammo&0xFFFFFFFF,remaining]
        assert u.reg_read(UC_X86_REG_EIP)==0x70C3C6 and u.reg_read(UC_X86_REG_ESP)==sp
        cases.append(dict(ammo=ammo,start=start,duration=duration,inputs=inputs,
                          crc_state=bytes(u.mem_read(crc,12)).hex(),passed=True))
    assert cases[0]['crc_state']==cases[1]['crc_state']
    assert cases[3]['crc_state']==cases[4]['crc_state']==cases[5]['crc_state']
    assert len({cases[i]['crc_state'] for i in (0,2,3,6,7)})==5
    with output.open('x',encoding='utf-8') as f:
        json.dump(dict(binary_sha256=digest,passed=len(cases),cases=cases,
                       limitations=['Synthetic memory/frame, only 70C38D..70C3C6 executed.',
                                    'Original CRC helpers execute; hooks observe only, no stubs.',
                                    'Not whole-object/frame CRC, multiplayer, save or patch validation.']),f,indent=2)
    print(json.dumps(dict(output=str(output),passed=len(cases))))


if __name__=='__main__': main()
