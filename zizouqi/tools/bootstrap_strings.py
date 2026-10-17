"""Resolve PE string operands in the saved bootstrap disassembly."""
import re, struct, json, hashlib
from pathlib import Path
root=Path(__file__).resolve().parents[2]
data=(root/'gamemd_359.exe').read_bytes()
pe=struct.unpack_from('<I',data,60)[0]
count=struct.unpack_from('<H',data,pe+6)[0]
opt=struct.unpack_from('<H',data,pe+20)[0]
base=struct.unpack_from('<I',data,pe+52)[0]
sections=[]
for i in range(count):
    off=pe+24+opt+i*40
    _,va,size,raw=struct.unpack_from('<IIII',data,off+8)
    sections.append((base+va,size,raw))
def string_at(address):
    for va,size,raw in sections:
        if va<=address<va+size:
            off=raw+address-va
            value=data[off:off+160].split(b'\0')[0]
            if value and all(32<=b<127 for b in value): return value.decode('ascii')
    return None
rows=[]
for line in (root/'zizouqi/evidence/mix-bootstrap.asm').read_text().splitlines():
    match=re.search(r'^\s*([0-9a-f]+):.*(?:push|mov).*0x([0-9a-f]+)\s*$',line)
    if match:
        value=string_at(int(match[2],16))
        if value: rows.append({'instruction_va':'0x'+match[1],'string_va':'0x'+match[2],'text':value})
result={'sha256':hashlib.sha256(data).hexdigest(),'scope':'string operands in partial bootstrap disassembly; not execution order proof','operands':rows}
(root/'zizouqi/evidence/bootstrap-strings.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps(result,indent=2))
