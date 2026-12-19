"""Discover checksum control flow in the pinned EXE, including NPSE jump islands.

This is an inventory for manual audit, not a proof of side-effect freedom.
Unknown indirect calls and external branch targets remain explicit.
"""
import argparse
import hashlib
import json
import struct
from pathlib import Path
import capstone
from capstone.x86_const import X86_OP_IMM
import pefile
from generate_layout import ROOT, HERE, SHA

PRIMITIVES={0x4a1ca0:'bool',0x4a1d50:'word',0x4a1de0:'buffer'}
SIDE_EFFECTS={0x4068e0:'debug_log',0x65c780:'advance_rng'}

def audit():
    raw=(ROOT/'gamemd.exe').read_bytes()
    if hashlib.sha256(raw).hexdigest()!=SHA:raise ValueError('unsupported EXE')
    pe=pefile.PE(data=raw)
    dis=capstone.Cs(capstone.CS_ARCH_X86,capstone.CS_MODE_32);dis.detail=True
    layout=json.loads((HERE/'layout.json').read_text())
    roots=[]
    for t in layout['types']:
        method=struct.unpack('<I',pe.get_data(t['vtable']-0x400000+0x34,4))[0]
        roots.append(dict(rtti=t['rtti'],vtable=t['vtable'],method=method))
    pending=[r['method'] for r in roots];functions={}
    def executable(address):
        section=pe.get_section_by_rva(address-0x400000)
        return section is not None and bool(section.Characteristics&0x20000000)
    while pending:
        start=pending.pop()
        if start in functions or start in PRIMITIVES or start in SIDE_EFFECTS:continue
        blocks=[start];instructions={};calls=set();unknown=[];external=[]
        while blocks:
            at=blocks.pop()
            while at not in instructions:
                if not executable(at):external.append(at);break
                decoded=list(dis.disasm(pe.get_data(at-0x400000,15),at,count=1))
                if not decoded:unknown.append(dict(address=at,instruction='undecodable'));break
                i=decoded[0];instructions[at]=i.mnemonic+' '+i.op_str
                following=at+i.size
                if i.mnemonic.startswith('ret'):break
                if i.mnemonic=='call':
                    if i.operands[0].type==X86_OP_IMM:
                        target=i.operands[0].imm;calls.add(target);pending.append(target)
                    else:unknown.append(dict(address=at,instruction=instructions[at]))
                if i.group(capstone.CS_GRP_JUMP):
                    if i.operands[0].type!=X86_OP_IMM:
                        unknown.append(dict(address=at,instruction=instructions[at]));break
                    blocks.append(i.operands[0].imm)
                    if i.mnemonic=='jmp':break
                at=following
                if len(instructions)>20000:raise ValueError(f'unbounded function at {start:x}')
        functions[start]=dict(instructions={hex(k):v for k,v in sorted(instructions.items())},
            calls=sorted(calls),unresolved=unknown,external=external,
            direct_side_effects=[SIDE_EFFECTS[x] for x in calls if x in SIDE_EFFECTS])
    return dict(exe_sha256=SHA,roots=roots,primitives={hex(k):v for k,v in PRIMITIVES.items()},
        functions={hex(k):v for k,v in sorted(functions.items())})

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args();result=audit()
    args.output.write_text(json.dumps(result,indent=2)+'\n')
    print(f"{len(result['roots'])} vtable roots, {len(result['functions'])} reachable functions; inventory only, not purity approval")
