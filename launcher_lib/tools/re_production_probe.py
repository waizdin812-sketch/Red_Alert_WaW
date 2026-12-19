"""EXE359 production observations. Disk identity AND loaded windows are required."""
import hashlib
import struct
from pathlib import Path
if __package__:
    from .audit_sync_binary import SHA256
else:
    from audit_sync_binary import SHA256

def production_configuration(exe, *, queue_transfers=False):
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
            dict(va=0x6ab204,name='cancel-all-queue',queueCheck='cancel'),
            dict(va=0x6ab236,name='cancel-one-queue',queueCheck='cancel'),
            dict(va=0x6ab28f,name='cancel-queue-result',queueResult='cancel'),
            dict(va=0x6ab773,name='produce-buy-queue',queueCheck='produce'),
            dict(va=0x6ab7cc,name='produce-queue-result',queueResult='produce'),
            dict(va=0x6521c9,name='general-event-queue',queueCheck='general',eventStackOffset=4)]
    queue_functions=[dict(va=0x6521c0,name='general-event-enqueue',queueResult='general')]
    transfers=[dict(va=0x64b9b3,after=0x64bd4b,bypass=0x64bda7,
                    name='outlist-serialize-to-dolist',scheduledFrame='eax')]
    if queue_transfers:
        transfers.append(dict(va=0x649dfb,after=0x649f4a,bypass=0x649f63,name='outlist-to-dolist-and-buffer'))
    for va,expected in ((0x6ab204,'813dc802a800800000007d7feb30'),
                        (0x6ab236,'813dc802a800800000007d4d'),
                        (0x6ab28a,'a3c802a800'),
                        (0x6ab28f,'f68424b000000001'),
                        (0x6ab773,'813dc802a800800000007d4d'),
                        (0x6ab7c7,'a3c802a800'),
                        (0x6ab7cc,'8a44241e84c0'),
                        (0x6521c0,'a184eda80089442407'),
                        (0x6521c9,'a1c802a8003d800000007d55'),
                        (0x652220,'a3c802a800b001c2700032c0c27000'),
                        (0x649dfb,'8b1584eda80003d1899440d702a800'),
                        (0x649f3d,'a3cc02a800890dc802a800'),
                        (0x649f4a,'8b7c24208b4c2434'),
                        (0x649f63,'2bf089742410'),
                        (0x64b9b3,'8d14c98d0c918b154c3da800898449d702a800'),
                        (0x64bd3e,'890dcc02a800a3c802a800'),
                        (0x64bd4b,'e984f9ffff'),
                        (0x64bda7,'8b8c24b4000000')):
        if pe.get_data(va-base,len(expected)//2).hex()!=expected:
            raise ValueError('Cancel queue branch/join differs at '+hex(va))
    # Modified event 0x26 dispatch is not the stock PacketTiming interpretation.
    dispatch=struct.unpack('<I',pe.get_data(0x4c8114-base+(0x26-1)*4,4))[0]
    if dispatch!=0xb9ee00: raise ValueError('Bulk production dispatch differs')
    sites=[window(s['va']) for s in functions+points+queue_functions]
    sites.extend(window(va) for s in transfers for va in (s['va'],s['after'],s['bypass']))
    pe.close()
    return dict(productionFunctions=functions, productionPoints=points,
        inputQueueFunctions=queue_functions,inputQueueTransfers=transfers,productionAuditSites=sites,
        inputQueueTransferStatus=dict(enabled=True,experimental=True,
            validated_path='outlist-serialize-to-dolist',
            extra_legacy_path_enabled=queue_transfers,
            reason='Serialized path passed 90-second two-process protocol-0 regression with 379 confirmed transfers; raw-copy legacy path remains opt-in. Natural UI, physical multi-PC and performance validation remain incomplete.'),
        productionCoverage=dict(version=5,functions=[s['name'] for s in functions],
            input_queue_paths=[s['name'] for s in points if s.get('queueCheck')],
            input_queue_transfers=[s['name'] for s in transfers],dispatch_storage=True,
            fields=['Object','QueuedObjects','Balance','OriginalBalance','Owner','IsSuspended','IsManual','OnHold','progress'],
            limitations=['Factory IDs and heap IDs are candidates; lifecycle reuse must be checked.',
                'Snapshots cover these call boundaries, not every instruction or all object creation/destruction.',
                'Selected cancel and ordinary/bulk production capacity checks retain attempted events and local queue outcomes at audited immediate joins. Earlier UI rejection, other input paths and network delivery remain uncovered.',
                'General stack-event enqueue observes the event after frame stamping and the real function return. This helper is not used by every event producer.',
                'Serialized OutList-to-DoList scheduling and dispatch storage slots are local observations, not socket delivery or globally unique command IDs.',
                'Queue snapshots capped at 512 entries; truncation is explicit.']))
