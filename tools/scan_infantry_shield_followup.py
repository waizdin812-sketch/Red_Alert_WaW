"""Raw relative-call candidates and selected field patterns, not proven code xrefs."""
import argparse
import hashlib
import json
import struct
from pathlib import Path
import pefile
from export_infantry_pe_evidence import EXPECTED_SHA256

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--output', type=Path, required=True)
args = parser.parse_args()
raw = Path('gamemd.exe').read_bytes()
digest = hashlib.sha256(raw).hexdigest()
assert digest == EXPECTED_SHA256
pe = pefile.PE(data=raw, fast_load=True)
targets = {0x70E360, 0x70E380, 0x70E2B0, 0x705E00, 0x706640, 0x70E5A0}
rows, fields, pointers = [], [], []
for section in pe.sections:
    data = section.get_data()
    va = pe.OPTIONAL_HEADER.ImageBase + section.VirtualAddress
    if section.Characteristics & 0x20000000:
        for i in range(len(data) - 4):
            if data[i] == 0xE8:
                target = va + i + 5 + struct.unpack_from('<i', data, i + 1)[0]
                if target in targets:
                    rows.append({'va': hex(va+i), 'bytes': data[i:i+5].hex(), 'target': hex(target)})
        for field in (0x18C, 0x194, 0x1A4, 0x1C4):
            pattern = struct.pack('<I', field)
            start = 0
            while (index := data.find(pattern, start)) >= 0:
                address = va + index
                if 0x517A00 <= address <= 0x523600 or 0x6F0000 <= address <= 0x711000:
                    fields.append({'field': hex(field), 'pattern_va': hex(address),
                                   'context_va': hex(address-3), 'bytes': data[max(0,index-3):index+10].hex()})
                start = index + 1
    for target in (0x522600, 0x517FA0):
        pattern, start = struct.pack('<I', target), 0
        while (index := data.find(pattern, start)) >= 0:
            pointers.append({'va': hex(va+index), 'target': hex(target), 'bytes': pattern.hex()})
            start = index + 1
out = {'binary_sha256': digest, 'raw_call_candidates': rows, 'field_patterns': fields,
       'raw_pointer_candidates': pointers, 'limitations': ['Byte-pattern candidates may be data or unaligned; verify anchored instructions before citing.']}
path = args.output
with path.open('x', encoding='utf-8') as f:
    json.dump(out, f, indent=2)
print(json.dumps({'output': str(path), 'raw_call_candidates': rows}))
