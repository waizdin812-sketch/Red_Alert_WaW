"""EXE359 production observations. Disk identity AND loaded windows are required."""
import hashlib
import struct
from pathlib import Path
if __package__:
    from .audit_sync_binary import SHA256
else:
    from audit_sync_binary import SHA256

def production_configuration(exe):
    import pefile
    import capstone
    raw=Path(exe).read_bytes()
    if hashlib.sha256(raw).hexdigest()!=SHA256:
        raise ValueError('Unsupported production probe image')
    pe=pefile.PE(data=raw)
    base=pe.OPTIONAL_HEADER.ImageBase
    decoder=capstone.Cs(capstone.CS_ARCH_X86,capstone.CS_MODE_32)
    def window(va):
        data=b''
        for ins in decoder.disasm(pe.get_data(va-base,32),va):
            data+=ins.bytes
            if len(data)>=8: return dict(va=va,bytes=data.hex())
        raise ValueError('Invalid production instruction window')
    functions=[dict(va=va,name=name,args=args) for va,name,args in [
        (0x4c9c70,'DemandProduction',3),(0x4c9e10,'SetObject',1),
        (0x4c9e60,'Suspend',1),(0x4c9ea0,'Unsuspend',1),
        (0x4c9ff0,'AbandonProduction',0),(0x4ca1a0,'CompletedProduction',0),
        (0x4ca5a0,'StartProduction',0),(0x4ca620,'RemoveOneFromQueue',1)]]
    points=[dict(va=0xc4b000,name='autoload-enter'),
            dict(va=0xc4b094,name='autoload-query'),
            dict(va=0x4fb650,name='autoload-exit'),
            dict(va=0x6ab204,name='cancel-all-queue'),
            dict(va=0x6ab236,name='cancel-one-queue')]
    # Modified event 0x26 dispatch is not the stock PacketTiming interpretation.
    dispatch=struct.unpack('<I',pe.get_data(0x4c8114-base+(0x26-1)*4,4))[0]
    if dispatch!=0xb9ee00: raise ValueError('Bulk production dispatch differs')
    sites=[window(s['va']) for s in functions+points]
    pe.close()
    return dict(productionFunctions=functions, productionPoints=points,productionAuditSites=sites,
        productionCoverage=dict(version=1,functions=[s['name'] for s in functions],
            fields=['Object','QueuedObjects','Balance','OriginalBalance','Owner','IsSuspended','IsManual','OnHold','progress'],
            limitations=['Factory IDs and heap IDs are candidates; lifecycle reuse must be checked.',
                'Snapshots cover these call boundaries, not every instruction or all object creation/destruction.',
                'Cancel queue capacity observations do not cover every input rejection or network delivery.',
                'Queue snapshots capped at 512 entries; truncation is explicit.']))
