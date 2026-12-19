"""Decode current binary candidates without trusting historical address labels."""
from pathlib import Path
import json
import capstone
import pefile
from audit_baseline import ROOT,HERE,sha

CANDIDATES = {
    'logic_update_candidate':(0x55AFB0,0x55BA00),
    'main_loop_candidate':(0x55D000,0x55DF00),
    'auto_target_candidate':(0x6F7CA0,0x6F8960),
    'target_scan_candidate':(0x6F8960,0x6F90A0),
    'select_auto_target_candidate':(0x6F8DF0,0x6F9DA1),
    'area_damage_candidate':(0x489280,0x48A620),
    'sync_crc':(0x64DAB0,0x64DE80),
}

def main():
    data=(ROOT/'gamemd.exe').read_bytes()
    pe=pefile.PE(data=data)
    base=pe.OPTIONAL_HEADER.ImageBase
    cs=capstone.Cs(capstone.CS_ARCH_X86,capstone.CS_MODE_32)
    cs.detail=True
    imports={i.address:i.name.decode() for e in pe.DIRECTORY_ENTRY_IMPORT for i in e.imports if i.name}
    thread_imports={a:n for a,n in imports.items() if any(k in n for k in ['CreateThread','ThreadAffinity','ThreadPriority','CriticalSection'])}
    refs=[]
    # Exact IAT instruction patterns are evidence even when linear sweep misses embedded code.
    for sec in pe.sections:
        if not sec.Characteristics & 0x20000000: continue
        block=sec.get_data()
        for address,name in thread_imports.items():
            for prefix in (b'\xff\x15', b'\xff\x25'):
                pattern=prefix+address.to_bytes(4,'little')
                start=0
                while (off:=block.find(pattern,start))>=0:
                    va=base+sec.VirtualAddress+off
                    refs.append({'va':hex(va),'import':name,'bytes':pattern.hex()})
                    start=off+1
    (HERE/'thread_import_refs.json').write_text(json.dumps({'exe_sha256':sha(data),'references':refs},indent=2)+'\n')
    out=HERE/'disassembly';out.mkdir(exist_ok=True)
    for name,(start,end) in CANDIDATES.items():
        rows=[f'# exe SHA256 {sha(data)}; addresses are candidates, not validated hook sites']
        rows += [f'{i.address:08X}  {i.bytes.hex():24s} {i.mnemonic:8s} {i.op_str}' for i in cs.disasm(pe.get_data(start-base,end-start),start)]
        (out/(name+'.asm')).write_text('\n'.join(rows)+'\n')
    print(json.dumps({'thread_creation_refs':[r for r in refs if r['import']=='CreateThread'], 'total_threading_refs':len(refs),'candidate_regions':list(CANDIDATES)},indent=2))

if __name__=='__main__':main()
