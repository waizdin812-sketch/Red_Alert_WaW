"""Static EXE359 fixture command candidates, not historical RE causality."""
import hashlib
import json
import struct
from pathlib import Path
import capstone
import pefile
from tools.audit_sync_binary import SHA256

def inspect(path):
    raw=path.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=SHA256: raise ValueError('EXE359 required')
    pe=pefile.PE(data=raw);base=pe.OPTIONAL_HEADER.ImageBase
    decoder=capstone.Cs(capstone.CS_ARCH_X86,capstone.CS_MODE_32)
    targets={'logic_update_candidate':0x55AFB0}
    for name,slot in [('unit_set_target',0x3c8),('unit_queue_mission',0x1e8)]:
        targets[name]=struct.unpack('<I',pe.get_data(0x7F5C70+slot-base,4))[0]
    for name,slot in [('aircraft_set_destination',0x480),('aircraft_queue_mission',0x1e8)]:
        targets[name]=struct.unpack('<I',pe.get_data(0x7E22A4+slot-base,4))[0]
    result={'exe_sha256':SHA256,'targets':{}}
    for name,va in targets.items():
        instructions=[];prefix=b''
        for ins in decoder.disasm(pe.get_data(va-base,256),va):
            instructions.append(dict(address=hex(ins.address),bytes=ins.bytes.hex(),instruction=ins.mnemonic+' '+ins.op_str))
            if len(prefix)<8: prefix+=ins.bytes
            if ins.mnemonic.startswith('ret'): break
        result['targets'][name]=dict(va=va,bytes=prefix.hex(),instructions=instructions)
    return result

if __name__=='__main__':
    result=inspect(Path('gamemd.exe'))
    Path('docs/re-fixture-command-audit.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(result,indent=2))
