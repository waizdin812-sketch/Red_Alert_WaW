"""Verify shield-followup evidence identity, bytes and synthetic results."""
import argparse, hashlib, json, struct
from pathlib import Path
import capstone, pefile
from export_infantry_pe_evidence import EXPECTED_SHA256

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if a.output.exists():p.error('Refusing overwrite')
    raw=Path('gamemd.exe').read_bytes();digest=hashlib.sha256(raw).hexdigest();assert digest==EXPECTED_SHA256
    pe=pefile.PE(data=raw,fast_load=True);base=pe.OPTIONAL_HEADER.ImageBase;md=capstone.Cs(capstone.CS_ARCH_X86,capstone.CS_MODE_32)
    names=['entry','slots','foot_damage','techno_damage','invulnerability','timer_effect','health','state_machine','render_dispatch','render_wrapper','render_core']
    failures=[];unique=set();files=[]
    def check(va,hexbytes,label):
        address=int(va,0) if isinstance(va,str) else va;expected=bytes.fromhex(hexbytes);actual=pe.get_data(address-base,len(expected));unique.update(range(address,address+len(expected)))
        if actual!=expected:failures.append(label)
    for name in names:
        path=Path(f'doc/gamemd_infantry_shield_followup_{name}_20261029.json'); blob=path.read_bytes();ev=json.loads(blob)
        assert ev['binary_sha256']==digest
        for w in ev.get('windows',[]):check(w['va'],w['bytes'],str(path))
        for s in ev.get('slots',[]):
            check(s['pointer_va'],s['bytes'],str(path));assert struct.unpack('<I',bytes.fromhex(s['bytes']))[0]==int(s['target'],0)
        for row in ev.get('walks',[]):
            assert not row['limit_hit'] and not row['overlapping_instruction_bytes'];assert row['instruction_count']==len(row['instructions'])
            addrs={x['va'] for x in row['instructions']}
            for ins in row['instructions']:
                check(ins['va'],ins['bytes'],str(path));decoded=next(md.disasm(bytes.fromhex(ins['bytes']),int(ins['va'],0),count=1));assert decoded.mnemonic==ins['mnemonic'] and decoded.op_str==ins['operands'];assert set(ins['successors']).issubset(addrs)
        verification=ev.get('ghidra_verification')
        if verification:
            assert verification['mismatches']==0
            source=Path(verification['path']);assert hashlib.sha256(source.read_bytes()).hexdigest()==verification['sha256']
            assert verification['records']==len(verification['checks'])
            for item in verification['checks']:check(item['va'],item['ghidra_bytes'],str(source))
        files.append({'path':str(path),'sha256':hashlib.sha256(blob).hexdigest(),'issues':[i for w in ev.get('walks',[]) for i in w['issues']]})
    em=Path('doc/gamemd_infantry_shield_followup_emulation_20261029.json');blob=em.read_bytes();ev=json.loads(blob);assert ev['binary_sha256']==digest and ev['passed']==len(ev['cases'])==14 and ev['failed']==0 and all(x['passed'] for x in ev['cases']);files.append({'path':str(em),'sha256':hashlib.sha256(blob).hexdigest(),'cases':14})
    rawc=Path('doc/gamemd_infantry_shield_followup_raw_candidates_20261029.json')
    if rawc.exists():
        ev=json.loads(rawc.read_text());assert ev['binary_sha256']==digest
    out={'schema':'infantry-shield-followup-audit-v1','binary_sha256':digest,'files':files,'unique_byte_addresses':len(unique),'failures':failures,'emulation_cases':14,'limitations':['Raw candidates are retained as search leads, not proof of instruction boundaries.','Byte and synthetic CPU checks do not prove game runtime, save/load or multiplayer behavior.']}
    with a.output.open('x',encoding='utf-8') as f:json.dump(out,f,ensure_ascii=False,indent=2);f.write('\n')
    print(json.dumps({'output':str(a.output),'files':len(files),'unique_byte_addresses':len(unique),'failures':failures}));
    if failures:raise SystemExit(1)
if __name__=='__main__':main()
