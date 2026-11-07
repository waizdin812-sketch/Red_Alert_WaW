"""Audit Gatling followup against immutable PE and enumerate rel32 candidates."""
from __future__ import annotations
import argparse, hashlib, json, struct
from pathlib import Path
import pefile
from export_infantry_pe_evidence import EXPECTED_SHA256

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output',type=Path,required=True)
    a=p.parse_args()
    if a.output.exists(): p.error('Refusing overwrite')
    raw=Path('gamemd.exe').read_bytes()
    digest=hashlib.sha256(raw).hexdigest()
    assert digest==EXPECTED_SHA256
    pe=pefile.PE(data=raw,fast_load=True)
    base=pe.OPTIONAL_HEADER.ImageBase
    def read(va,n):
        for s in pe.sections:
            delta=va-base-s.VirtualAddress
            if 0<=delta and delta+n<=s.SizeOfRawData:
                off=s.PointerToRawData+delta
                return raw[off:off+n]
        raise ValueError(hex(va))
    failures=[]; verified=set(); inputs=[]; allwalks={}
    def check(va,b,source):
        actual=read(va,len(b))
        if actual!=b: failures.append({'source':source,'va':hex(va),'reason':'byte mismatch'})
        verified.update(range(va,va+len(b)))
    for path in sorted(Path('doc').glob('gamemd_infantry_gatling_followup_*_20261029.json')):
        data=json.loads(path.read_text(encoding='utf-8'))
        if data.get('schema')!='infantry-pe-evidence-v1': continue
        assert data['binary_sha256']==digest
        inputs.append({'path':str(path),'sha256':hashlib.sha256(path.read_bytes()).hexdigest()})
        for w in data['windows']: check(int(w['va'],16),bytes.fromhex(w['bytes']),str(path))
        for s in data['strings']: check(int(s['va'],16),bytes.fromhex(s['bytes']),str(path))
        for s in data['slots']: check(int(s['pointer_va'],16),bytes.fromhex(s['bytes']),str(path))
        for w in data['walks']:
            allwalks[int(w['entry'],16)]=w
            if w['limit_hit'] or w['overlapping_instruction_bytes']: failures.append({'source':str(path),'entry':w['entry'],'reason':'limit/overlap'})
            for i in w['instructions']:
                if 'bytes' in i: check(int(i['va'],16),bytes.fromhex(i['bytes']),str(path))
            if len(w['instructions'])!=w['instruction_count']: failures.append({'source':str(path),'reason':'count'})
    # Exact rel32 byte candidates: completeness applies to this encoding only,
    # not indirect dispatch, runtime rewriting, or instruction-boundary validity.
    targets={0x70DDD0,0x70DDF0,0x70DE00,0x70DE20,0x70DE40,0x70DE70,0x70E000}
    candidates=[]
    for s in pe.sections:
        if not s.Characteristics&0x20000000: continue
        buf=raw[s.PointerToRawData:s.PointerToRawData+s.SizeOfRawData]
        for i in range(max(0,len(buf)-4)):
            if buf[i] not in (0xE8,0xE9): continue
            va=base+s.VirtualAddress+i
            dest=(va+5+struct.unpack_from('<i',buf,i+1)[0])&0xffffffff
            if dest in targets:
                candidates.append({'va':hex(va),'target':hex(dest),'opcode':'call' if buf[i]==0xE8 else 'jmp','bytes':buf[i:i+5].hex(),'section':s.Name.rstrip(b'\0').decode()})
    # Resolve the one known Unit error-code jump table by exact count guard and entries.
    entries=list(struct.unpack('<12I',read(0x737148,48)))
    unit_ins={}
    for entry in [0x736DF0]+sorted(set(entries)):
        if entry==0x737063: continue  # already a direct successor in entry walk
        for row in allwalks[entry]['instructions']: unit_ins[int(row['va'],16)]=row
    unresolved=[]
    for va,row in unit_ins.items():
        for successor in row.get('successors',[]):
            if int(successor,16) not in unit_ins: unresolved.append([hex(va),successor])
    assert not unresolved
    # Independently verify chosen scheduler walks provided by the parent agent.
    scheduler=[]
    for name, selected in [
        ('gamemd_infantry_reload_update_verified_followup_20261029.json',{0x51BAB0,0x6F9E50}),
        ('gamemd_infantry_reload_initialization_followup_20261029.json',{0x4DA530})]:
        path=Path('doc')/name
        data=json.loads(path.read_text(encoding='utf-8'))
        assert data['binary_sha256']==digest
        for w in data['walks']:
            if int(w['entry'],16) not in selected: continue
            for row in w['instructions']:
                check(int(row['va'],16),bytes.fromhex(row['bytes']),str(path))
            scheduler.append({'entry':w['entry'],'source':str(path),'instructions':w['instruction_count'],'issues':w['issues'],'direct_rise_decay_calls':[row for row in w['instructions'] if row.get('call_target') in {'0x70de70','0x70e000'}]})
    emu_path=Path('doc/gamemd_infantry_gatling_followup_emulation_20261029.json')
    emu=json.loads(emu_path.read_text(encoding='utf-8'))
    assert emu['binary_sha256']==digest and emu['passed']==emu['count']==len(emu['cases'])==25
    result={'schema':'infantry-gatling-followup-audit-v1','binary_sha256':digest,'inputs':inputs,'unique_verified_byte_addresses':len(verified),'failures':failures,'rel32_candidates':candidates,'unit_error_dispatch':{'jump_va':'0x736E77','table_va':'0x737148','table_entries':[hex(x) for x in entries],'instruction_count_union':len(unit_ins),'unresolved_successors':unresolved,'scope':'12 entries from unsigned error-code <=11 guard; no dynamic index proof'},'scheduler_direct_call_scan':scheduler,'emulation':{'path':str(emu_path),'sha256':hashlib.sha256(emu_path.read_bytes()).hexdigest(),'passed':emu['passed'],'count':emu['count']},'limitations':['Rel32 byte scan includes possible embedded-data/interior-instruction false positives and excludes indirect calls.','Absence of direct rise/decay calls in selected scheduler bodies is bounded; callees and virtual dispatch are not recursively covered.','Window byte verification does not establish instruction alignment. Early exploratory windows at 0x5237D0 and 0x51A280 are not cited as instruction evidence; aligned replacements and constructor CFG are used.','All findings apply to current extended PE; no clean-official attribution, complete gameplay, save/load, networking, or patch validation.']}
    with a.output.open('x',encoding='utf-8') as f: json.dump(result,f,ensure_ascii=False,indent=2);f.write('\n')
    print(json.dumps({'output':str(a.output),'verified':len(verified),'failures':len(failures),'rel32_candidates':len(candidates),'unit_union':len(unit_ins),'tests_passed':emu['passed']}))
    if failures: raise SystemExit(1)
if __name__=='__main__':main()
