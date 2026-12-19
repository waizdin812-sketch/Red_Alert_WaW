"""Read-only EXE359 damage candidates; never equates a static edge with causality."""
import argparse
import hashlib
import json
import struct
import re
from pathlib import Path
import capstone as cs
import pefile
try:
    from .audit_sync_binary import SHA256
except ImportError:
    from audit_sync_binary import SHA256


def inspect(path):
    raw=path.read_bytes()
    digest=hashlib.sha256(raw).hexdigest()
    if digest!=SHA256:
        raise ValueError('Only audited EXE359 is supported')
    pe=pefile.PE(data=raw)
    base=pe.OPTIONAL_HEADER.ImageBase
    decoder=cs.Cs(cs.CS_ARCH_X86,cs.CS_MODE_32);decoder.detail=True
    def executable(va):
        return any(s.IMAGE_SCN_MEM_EXECUTE and s.VirtualAddress<=va-base<
                   s.VirtualAddress+s.SizeOfRawData for s in pe.sections)
    def instruction(va):
        if not executable(va): return None
        return next(decoder.disasm(pe.get_data(va-base,15),va,count=1),None)
    def row(ins):
        return dict(address=hex(ins.address),bytes=ins.bytes.hex(),
                    instruction=ins.mnemonic+' '+ins.op_str)
    tables=[]
    for kind,start in [('Aircraft',0x413D20),('Building',0x43B740)]:
        prefix=[]
        for ins in decoder.disasm(pe.get_data(start-base,1800),start):
            prefix.append(row(ins))
            if ins.mnemonic=='mov' and ins.op_str.startswith('dword ptr [esi], 0x'):
                table=int(ins.op_str.split(', ')[1],16)
                target=struct.unpack('<I',pe.get_data(table+0x16c-base,4))[0]
                tables.append(dict(kind=kind,constructor=hex(start),vtable=hex(table),
                    damage_slot='0x16c',damage_target=hex(target),constructor_prefix=prefix))
                break
            if ins.group(cs.CS_GRP_JUMP) or ins.group(cs.CS_GRP_RET):
                raise ValueError('Constructor requires explicit flow analysis: '+kind)
        else: raise ValueError('Primary vtable assignment not found: '+kind)
    switch_guard=bytes.fromhex('8d47fe83f8030f878f040000ff2485182c4400')
    if pe.get_data(0x44246a-base,len(switch_guard))!=switch_guard:
        raise ValueError('Building damage switch bounds or table changed')
    switch_targets=struct.unpack('<4I',pe.get_data(0x442c18-base,16))
    if not all(executable(target) for target in switch_targets):
        raise ValueError('Building damage switch contains non-code target')
    def walk(entry):
        pending=[entry];seen={};edges=[];unresolved=[]
        while pending and len(seen)<6000:
            address=pending.pop()
            if address in seen: continue
            ins=instruction(address)
            if ins is None:
                unresolved.append(dict(address=hex(address),reason='unmapped or undecodable'));continue
            seen[address]=row(ins)
            target=(ins.operands[0].imm if ins.operands and ins.operands[0].type==cs.x86.X86_OP_IMM else None)
            if ins.group(cs.CS_GRP_CALL):
                edges.append(dict(site=hex(address),kind='call',target=hex(target) if target is not None else None,operand=ins.op_str))
            if ins.group(cs.CS_GRP_JUMP):
                edges.append(dict(site=hex(address),kind='jump',target=hex(target) if target is not None else None,operand=ins.op_str))
                if address==0x442476:
                    for index,branch in enumerate(switch_targets):
                        edges.append(dict(site=hex(address),kind='bounded-switch',index=index,damage_result=index+2,target=hex(branch)))
                        pending.append(branch)
                elif target is None: unresolved.append(dict(address=hex(address),reason='indirect jump'))
                else: pending.append(target)
                if ins.mnemonic=='jmp': continue
            if ins.group(cs.CS_GRP_RET): continue
            if ins.mnemonic in ('int3','ud2','hlt'):
                unresolved.append(dict(address=hex(address),reason='trap'));continue
            pending.append(address+ins.size)
        if pending: unresolved.append(dict(reason='instruction budget exhausted',pending=len(pending)))
        return dict(entry=hex(entry),instructions=[seen[a] for a in sorted(seen)],
            edges=edges,unresolved=unresolved,
            scope='intraprocedural branch traversal; calls recorded but not expanded; indirect jumps unknown')
    functions={t['kind']:walk(int(t['damage_target'],16)) for t in tables}
    helpers={name:walk(address) for name,address in [('radio_link_at',0x65ad30),
        ('passenger_helper_candidate',0x473450),('distance_candidate',0x41c380)]}
    lookup={int(r['address'],16):r for f in functions.values() for r in f['instructions']}
    candidates=[]
    for address,purpose,inputs in [
        (0x4422db,'building radio link snapshot bounds',['ESI=building','[ESI+0xe8]=capacity']),
        (0x442301,'radio link candidate before null filter',['EAX=link','EBX=index','ESI=building']),
        (0x44242a,'base building damage result',['EAX=result','ESI=building','[ESI+0x6c]=health']),
        (0x442523,'saved link selected for destruction loop',['EBX=index','[ESP+0x18]=saved vector','[ESP+0x24]=count']),
        (0xc33d9c,'extension compares helper result to linked object',['EAX=helper result','EDI=linked object','ESI=building']),
        (0xc33da5,'distance threshold before signed comparison',['EAX=distance candidate','EDI=linked object','ESI=building']),
        (0x442599,'type flag selecting linked object disposition',['AL=building type byte +0x16cb','EDI=linked object']),
        (0x4425ee,'linked object damage call',['ECX=linked object','EDX=vtable','stack=seven ReceiveDamage arguments']),
        (0x4165f1,'aircraft base damage result',['EAX=result','ESI=aircraft']),
        (0xc2e846,'aircraft extension random result',['EAX=ranged result','ESI=aircraft']),
        (0xc2e896,'aircraft chance comparison result',['AH=x87 status bits','ESI=aircraft']),
        (0xc2e8ca,'created object health write',['EAX=new value','EBX=created object','[EBX+0x6c]=old health'])]:
        candidates.append(dict(**lookup[address],purpose=purpose,inputs=inputs,
            status='static-candidate-not-installed',limitations='Registers before instruction only; runtime identity and hook overlap need verification'))
    result=dict(sha256=digest,evidence_kind='static-file-bytes',tables=tables,functions=functions,
        helpers=helpers,probe_candidates=candidates,
        damage_switch=dict(site='0x442476',table='0x442c18',result_range=[2,5],targets=[hex(t) for t in switch_targets]),
        limitations=['Slot 0x16c semantic name comes from local YRpp ObjectClass declaration order.',
            'No runtime paths, field lifetimes, root cause or multiplayer divergence established.',
            'In-memory DLL patches and unresolved indirect jumps are not covered.'])
    pe.close()
    return result


def verify_export(exe,export):
    text=export.read_text(encoding='utf-8')
    if 'SHA256='+SHA256 not in text or 'EXPORT_COMPLETE' not in text:
        raise ValueError('Missing identity or export completion marker')
    pe=pefile.PE(str(exe));count=0
    try:
        for address,encoded in re.findall(r'^INSN ([0-9a-f]+) ([0-9a-f]+) ',text,re.M):
            expected=bytes.fromhex(encoded)
            if pe.get_data(int(address,16)-pe.OPTIONAL_HEADER.ImageBase,len(expected))!=expected:
                raise ValueError('Database bytes differ at '+address)
            count+=1
    finally: pe.close()
    if not count: raise ValueError('No exported instructions')
    return dict(instructions_verified=count,export_sha256=hashlib.sha256(export.read_bytes()).hexdigest(),
                scope='exported instructions only; database function boundaries may be incomplete')


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--exe',type=Path,default=Path('gamemd.exe'))
    parser.add_argument('--output',type=Path,default=Path('docs/airfield-damage-audit.json'))
    parser.add_argument('--ghidra-export',type=Path,default=Path('docs/airfield-damage-ghidra.txt'))
    args=parser.parse_args();result=inspect(args.exe)
    result['ghidra_export_verification']=verify_export(args.exe,args.ghidra_export)
    args.output.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(dict(sha256=result['sha256'],tables=[{k:v for k,v in t.items() if k!='constructor_prefix'} for t in result['tables']],
        functions={k:dict(entry=f['entry'],instructions=len(f['instructions']),unresolved=f['unresolved'],
        extension_edges=[e for e in f['edges'] if e['target'] and int(e['target'],16)>=0xB00000]) for k,f in result['functions'].items()})))

if __name__=='__main__': main()
