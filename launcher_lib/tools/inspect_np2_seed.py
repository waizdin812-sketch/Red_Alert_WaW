"""Read-only candidate references; disassembly candidates are not runtime proof."""
from pathlib import Path
import hashlib,json
import capstone,pefile

def inspect(path):
    raw=path.read_bytes()
    digest=hashlib.sha256(raw).hexdigest()
    if digest!='a0c23ecf5d0f83d826153de7ed29d955b40b5a25a28fa52dcfa0580cc4404c9a':
        raise ValueError('Unsupported NP2')
    pe=pefile.PE(data=raw);base=pe.OPTIONAL_HEADER.ImageBase
    decoder=capstone.Cs(capstone.CS_ARCH_X86,capstone.CS_MODE_32);decoder.detail=True
    targets={0xa8ed94:'game-seed',0xa8ed98:'alternate-seed'}
    for token in (b'Seed\0',b'Settings\0'):
        offset=raw.find(token)
        while offset>=0:
            targets[base+pe.get_rva_from_offset(offset)]=token.decode('ascii').rstrip(chr(0))
            offset=raw.find(token,offset+1)
    found=[]
    for section in pe.sections:
        if not section.Characteristics & 0x20000000:continue
        decoder.skipdata=True
        for ins in decoder.disasm(section.get_data(),base+section.VirtualAddress):
            if ins.id==0:continue
            matches=[]
            for op in ins.operands:
                address=op.imm if op.type==capstone.CS_OP_IMM else op.mem.disp if op.type==capstone.CS_OP_MEM else None
                if address in targets:matches.append(targets[address])
            if matches:found.append(dict(rva=hex(ins.address-base),bytes=ins.bytes.hex(),mnemonic=ins.mnemonic,operands=ins.op_str,targets=matches))
    confirmed_chain=dict(
        seed_read=dict(rva='0x687d',default_field='EBX+0x1f4',key='Seed',
                       section='Settings',reader_rva='0x19b0',reader_target='gamemd!0x5276d0',
                       result_store='EBX+0x1f4'),
        seed_handoff=dict(function_rva='0xa130',source='EBX+0x1f4',
                          target_slot='[0x100321c8]',target_value='gamemd!0xa8ed94',
                          store_rva='0xa16c',operation='[target]=source'))
    return dict(sha256=digest,image_base=hex(base),targets={hex(k):v for k,v in targets.items()},
                confirmed_chain=confirmed_chain,candidates=found,
        exports=[dict(name=e.name.decode() if e.name else None,rva=hex(e.address)) for e in pe.DIRECTORY_ENTRY_EXPORT.symbols if e.name and any(t in e.name.lower() for t in (b'spawn',b'init'))],
        limitation='Linear executable-section scan; candidates need anchored control-flow verification; indirect references may be absent.')

if __name__=='__main__':
    result=inspect(Path('CnCNet-Spawner-NP2.dll'))
    Path('docs/np2-seed-candidates.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
    print(json.dumps(result))
