"""Trace EXE359 area damage branches, retaining unresolved edges explicitly."""
import argparse
import hashlib
import json
from pathlib import Path
import capstone as cs
import pefile
try:
    from .audit_sync_binary import SHA256
    from .audit_airfield_damage import verify_export
except ImportError:
    from audit_sync_binary import SHA256
    from audit_airfield_damage import verify_export


def inspect(path):
    raw=path.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=SHA256:
        raise ValueError('Unsupported image')
    pe=pefile.PE(data=raw)
    base=pe.OPTIONAL_HEADER.ImageBase
    decoder=cs.Cs(cs.CS_ARCH_X86,cs.CS_MODE_32)
    decoder.detail=True
    pending=[0x489280]
    seen={}
    edges=[]
    unresolved=[]
    while pending and len(seen)<12000:
        va=pending.pop()
        if va in seen: continue
        executable=any(s.IMAGE_SCN_MEM_EXECUTE and s.VirtualAddress<=va-base<s.VirtualAddress+s.SizeOfRawData for s in pe.sections)
        ins=next(decoder.disasm(pe.get_data(va-base,15),va,count=1),None) if executable else None
        if ins is None:
            unresolved.append(dict(site=hex(va),reason='unmapped or undecodable'));continue
        seen[va]=dict(address=hex(va),bytes=ins.bytes.hex(),instruction=ins.mnemonic+' '+ins.op_str)
        target=ins.operands[0].imm if ins.operands and ins.operands[0].type==cs.x86.X86_OP_IMM else None
        if ins.group(cs.CS_GRP_CALL) or ins.group(cs.CS_GRP_JUMP):
            edges.append(dict(site=hex(va),kind='call' if ins.group(cs.CS_GRP_CALL) else 'jump',
                              target=hex(target) if target is not None else None,operand=ins.op_str))
        if ins.group(cs.CS_GRP_JUMP):
            if target is None: unresolved.append(dict(site=hex(va),reason='indirect jump'))
            else: pending.append(target)
            if ins.mnemonic=='jmp': continue
        if ins.group(cs.CS_GRP_RET): continue
        if ins.mnemonic in ('int3','ud2','hlt'):
            unresolved.append(dict(site=hex(va),reason='trap'));continue
        pending.append(va+ins.size)
    if pending: unresolved.append(dict(reason='instruction budget exhausted',pending=len(pending)))
    damage_calls=[]
    for edge in edges:
        if edge['kind']=='call' and '0x16c]' in edge['operand']:
            va=int(edge['site'],16)
            nearby=[r for address,r in sorted(seen.items()) if va-85<=address<=va+25]
            damage_calls.append(dict(**edge,instruction_context=nearby))
    result=dict(sha256=SHA256,entry='0x489280',evidence_kind='static-file-bytes',
                instructions=[seen[a] for a in sorted(seen)],edges=edges,unresolved=unresolved,
                damage_calls=damage_calls,
                limitations=['Direct branch traversal only; call bodies are not expanded.',
                             'Indirect damage targets depend on runtime vtables; no object lifetime or RE cause established.',
                             'DLL patches and unobserved runtime branches are not covered.'])
    pe.close()
    return result


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--exe',type=Path,default=Path('gamemd.exe'))
    parser.add_argument('--output',type=Path,default=Path('docs/area-damage-audit.json'))
    parser.add_argument('--export',type=Path,default=Path('docs/area-damage-ghidra.txt'))
    args=parser.parse_args()
    result=inspect(args.exe)
    result['ghidra_export_verification']=verify_export(args.exe,args.export)
    args.output.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(dict(instructions=len(result['instructions']),unresolved=result['unresolved'],
        damage_calls=result['damage_calls'],extensions=[e for e in result['edges'] if e['target'] and int(e['target'],16)>=0xb00000])))


if __name__=='__main__': main()
