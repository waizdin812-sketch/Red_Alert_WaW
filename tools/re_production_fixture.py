"""EXE359 isolated production requests; never enabled by the launcher."""
import hashlib
from pathlib import Path
import capstone
import pefile
from .audit_sync_binary import SHA256


def configuration(exe, role, stress_cycles=0):
    if type(stress_cycles) is not int or not 0<=stress_cycles<=32:
        raise ValueError('stress_cycles must be an integer in 0..32')
    if role not in ('sender', 'observer'):
        raise ValueError('Production fixture role must be explicit')
    raw = Path(exe).read_bytes()
    if hashlib.sha256(raw).hexdigest() != SHA256:
        raise ValueError('Production fixture requires exact audited EXE359')
    pe = pefile.PE(data=raw)
    base = pe.OPTIONAL_HEADER.ImageBase
    decoder = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
    targets = {}
    for name, start, end in (('target_constructor',0x4c65e0,0x4c6647),
                             ('production_constructor',0x4c6970,0x4c69dc),
                             ('placement_constructor',0x4c6ae0,0x4c6b60),
                             ('pack_target',0x6e6ab0,0x6e6b16),
                             ('queue_reference',0x646ef5,0x646f50),
                             ('logic',0x55afb0,0x55afb9)):
        data=pe.get_data(start-base,end-start)
        instructions=list(decoder.disasm(data,start))
        if sum(i.size for i in instructions)!=len(data):
            raise ValueError('Incomplete production fixture disassembly: '+name)
        targets[name]=dict(va=start,bytes=data.hex(),instructions=[
            dict(address=hex(i.address),bytes=i.bytes.hex(),instruction=i.mnemonic+' '+i.op_str)
            for i in instructions])
    pe.close()
    return dict(role=role,targets=targets,exe_sha256=SHA256,stressCycles=stress_cycles,
        scope='Isolated test: native event constructors, then mirrored audited OutList.Add on game logic thread. No direct factory/object state changes. Not UI input or historical RE reproduction.')
