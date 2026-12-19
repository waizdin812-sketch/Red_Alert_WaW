"""EXE359 selected production stores and factory lifetimes; not exhaustive coverage."""
import hashlib
from pathlib import Path
if __package__:
    from .audit_sync_binary import SHA256
else:
    from audit_sync_binary import SHA256


def configuration(exe):
    import pefile
    import capstone
    raw=Path(exe).read_bytes()
    if hashlib.sha256(raw).hexdigest()!=SHA256:raise ValueError('Production writes require exact EXE359')
    pe=pefile.PE(data=raw);base=pe.OPTIONAL_HEADER.ImageBase
    cs=capstone.Cs(capstone.CS_ARCH_X86,capstone.CS_MODE_32)
    cs.detail=True
    def field(name,offset,width,source=None,value=None,subtract=None):
        return dict(name=name,offset=offset,width=width,source=source,value=value,subtract=subtract)
    specs=[
        ('advance-progress',0x4c9b80,0x4c9b85,'esi',[field('progress',0x24,4,'edx')],'b301895624'),
        ('pay-production-cost',0x4c9bfd,0x4c9c06,'esi',[field('on_hold',0x5c,1,value=0),field('balance',0x60,4,'eax',subtract='edi')],'c6465c002bc7894660'),
        ('production-ready',0x4c9c0c,0x4c9c14,'esi',[field('suspended',0x70,1,'ebx')],'885e70a184eda800'),
        ('create-product-link',0x4c9da2,0x4c9da7,'esi',[field('object_pointer',0x58,4,'eax')],'8bcd894658'),
        ('set-production-cost',0x4c9de7,0x4c9ded,'esi',[field('balance',0x60,4,'eax')],'8b4e58894660'),
        ('suspend-production',0x4c9e71,0x4c9e78,'ecx',[field('manual',0x71,1,'eax'),field('suspended',0x70,1,value=1)],'884171c6417001'),
        ('resume-production',0x4c9ee5,0x4c9eeb,'esi',[field('suspended',0x70,1,value=0)],'33d2c6467000'),
        ('cancel-clear-cost',0x4ca04e,0x4ca056,'esi',[field('balance',0x60,4,'edi')],'83cdff3bc7897e60'),
        ('cancel-clear-product',0x4ca0ff,0x4ca107,'esi',[field('object_pointer',0x58,4,'edi')],'897e58a1ace7a800'),
    ]
    def window(va):
        data=b''
        for ins in cs.disasm(pe.get_data(va-base,32),va):
            data+=ins.bytes
            if len(data)>=5:return dict(va=va,bytes=data.hex())
        raise ValueError('Incomplete production instruction window')
    writes=[];sites=[]
    for name,start,end,pointer,fields,expected in specs:
        data=pe.get_data(start-base,end-start)
        if data.hex()!=expected:raise ValueError('Production store audit differs: '+name)
        instructions=list(cs.disasm(data,start))
        if sum(i.size for i in instructions)!=len(data):raise ValueError('Incomplete store block')
        for f in fields:
            stores=[i for i in instructions if i.mnemonic=='mov' and len(i.operands)==2 and
                    i.operands[0].type==capstone.x86.X86_OP_MEM and
                    i.reg_name(i.operands[0].mem.base)==pointer and
                    i.operands[0].mem.index==0 and i.operands[0].mem.disp==f['offset'] and
                    i.operands[0].size==f['width']]
            if len(stores)!=1:raise ValueError('Ambiguous selected field store: '+name)
            f.update(instruction_va=stores[0].address,instruction=stores[0].mnemonic+' '+stores[0].op_str,
                     instruction_bytes=stores[0].bytes.hex())
        confirm=window(end)
        writes.append(dict(name=name,va=start,after=end,pointer=pointer,fields=fields,
            bytes=data.hex(),afterBytes=confirm['bytes'],instructions=[dict(va=i.address,bytes=i.bytes.hex(),
            instruction=i.mnemonic+' '+i.op_str) for i in instructions]))
        sites.extend([dict(va=start,bytes=data.hex()),confirm])
    lifetime=[dict(va=0x4c98b0,name='constructor'),dict(va=0x4c9a10,name='destructor'),
              dict(va=0x4ca770,name='deleting-destructor')]
    sites.extend(window(s['va']) for s in lifetime)
    pe.close()
    return dict(productionWrites=writes,productionLifetimes=lifetime,productionWriteAuditSites=sites,
        productionWriteCoverage=dict(version=1,stores=[s['name'] for s in writes],
            limitations=['Selected straight-line native stores only; other stores and extension paths remain unobserved.',
                'Confirmation reads follow the audited block; not hardware race monitoring.',
                'Factory construction/destruction only; product object lifecycle and save/load paths are incomplete.',
                'Local birth sequences are provenance links, never portable object IDs.']))
