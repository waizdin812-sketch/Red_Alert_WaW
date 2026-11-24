import json
import capstone
import pefile
from audit_baseline import HERE,ROOT,sha


def main():
    raw=(ROOT/'gamemd.exe').read_bytes();pe=pefile.PE(data=raw);base=pe.OPTIONAL_HEADER.ImageBase
    cs=capstone.Cs(capstone.CS_ARCH_X86,capstone.CS_MODE_32)
    cs.detail=True
    entries={'logic':0x55afb0,'auto_target':0x6f7ca0,'area_damage':0x489280,
             'target_scan':0x6f8960,'facing_current':0x4c93d0}
    result={}
    for name,start in entries.items():
        visited=set();chain=[];pending=[start]
        while pending and len(visited)<12:
            address=pending.pop(0)
            if address in visited:continue
            visited.add(address)
            instructions=list(cs.disasm(pe.get_data(address-base,256),address))
            chain.append({'va':hex(address),'instructions':[f'{i.address:08X}: {i.mnemonic} {i.op_str}' for i in instructions]})
            for i in instructions:
                if i.mnemonic=='jmp' and len(i.operands)==1 and i.operands[0].type==capstone.x86.X86_OP_IMM:
                    target=i.operands[0].imm
                    if target>=0x800000 and any(s.VirtualAddress<=target-base<s.VirtualAddress+s.Misc_VirtualSize for s in pe.sections):
                        pending.append(target)
                if i.mnemonic in ('ret','retf','jmp'):break
        result[name]=chain
    (HERE/'entry_chains.json').write_text(json.dumps({'exe_sha256':sha(raw),'entries':result},indent=2)+'\n')
    for name,chain in result.items():
        print(name,[(x['va'],x['instructions'][:8]) for x in chain])

if __name__=='__main__':main()
