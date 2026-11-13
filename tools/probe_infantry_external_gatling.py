"""Execute the original external-effect gate with an actual Infantry vtable.
Starts inside the caller: does not prove that a live Temporal effect reaches it.
"""
import hashlib
import json
import struct
from pathlib import Path
import pefile
from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE
from unicorn.x86_const import UC_X86_REG_ESI, UC_X86_REG_ESP, UC_X86_REG_EIP, UC_X86_REG_EAX
from export_infantry_pe_evidence import EXPECTED_SHA256

def main():
    output = Path('log/gamemd_infantry_external_gatling_probe_20261111.json')
    if output.exists():
        raise FileExistsError(output)
    raw = Path('gamemd.exe').read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    assert digest == EXPECTED_SHA256
    pe = pefile.PE(data=raw, fast_load=True)
    mapped = pe.get_memory_mapped_image()
    cases = []
    obj, typ, effect, weapon = 0x20000000, 0x20002000, 0x20005000, 0x20008000
    sp = 0x30008000
    for enabled, stage, value, expected in [(0,2,40,(2,40)), (1,2,40,(1,30)), (1,2,1,(1,0)), (1,1,15,(1,5)), (1,0,0,(0,0))]:
        u = Uc(UC_ARCH_X86, UC_MODE_32)
        u.mem_map(pe.OPTIONAL_HEADER.ImageBase, (max(len(mapped),pe.OPTIONAL_HEADER.SizeOfImage)+4095)&~4095)
        u.mem_write(pe.OPTIONAL_HEADER.ImageBase,mapped)
        u.mem_map(obj,0x20000); u.mem_map(0x30000000,0x10000)
        def w(a,v): u.mem_write(a,struct.pack('<I',v))
        def r(a): return struct.unpack('<I',bytes(u.mem_read(a,4)))[0]
        w(obj,0x7EB058); w(obj+0x6C0,typ); w(effect+0x28,obj)
        w(obj+0x140,stage); w(obj+0x144,value)
        u.mem_write(typ+0xCD5,bytes([enabled]))
        w(typ+0xCD8,3); w(typ+0xD10,10)
        for i,t in enumerate((5,40,400)): w(typ+0xCDC+4*i,t)
        for i in range(12): w(typ+0x898+28*i,weapon)
        u.reg_write(UC_X86_REG_ESI,effect); u.reg_write(UC_X86_REG_ESP,sp)
        trace, stubs = [], []
        def hook(engine,address,size,data):
            trace.append(hex(address))
            if address in (0x405D40,0x406060):
                stubs.append(hex(address))
                esp=engine.reg_read(UC_X86_REG_ESP)
                engine.reg_write(UC_X86_REG_EIP,r(esp))
                engine.reg_write(UC_X86_REG_ESP,esp+4)
                engine.reg_write(UC_X86_REG_EAX,0)
        u.hook_add(UC_HOOK_CODE,hook)
        u.emu_start(0x71B0E7,0x71B110,timeout=1000000,count=4000)
        actual=(r(obj+0x140),r(obj+0x144))
        assert actual==expected,(actual,expected)
        assert u.reg_read(UC_X86_REG_EIP)==0x71B110
        assert u.reg_read(UC_X86_REG_ESP)==sp
        assert bytes(u.mem_read(obj+0x270,1))==b'\x01'
        assert ('0x70e000' in trace)==bool(enabled)
        cases.append(dict(enabled=enabled,initial=[stage,value],actual=actual,expected=expected,trace=trace,audio_stubs=stubs,passed=True))
    result=dict(binary_sha256=digest,entry='0x71B0E7',stop='0x71B110',infantry_vtable='0x7EB058',cases=cases,limitations=['Synthetic effect/Infantry/type/weapon memory; caller prefix and suffix not executed.','Original gate, real Infantry type getter and decay body execute; two audio routines are explicit no-op stubs.','No full game, natural scheduling, multiplayer or save/load validation.','Temporal naming is a reference-header interpretation; current PE directly establishes argument-to-target assignment and the gate.'])
    with output.open('x',encoding='utf-8') as f: json.dump(result,f,ensure_ascii=False,indent=2)
    print(json.dumps(dict(output=str(output),passed=len(cases),sha256=digest)))

if __name__=='__main__': main()
