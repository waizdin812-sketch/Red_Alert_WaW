"""Raw E8/E9 candidates, not instruction-boundary or reachability proof."""
import hashlib
import json
import struct
from pathlib import Path
import pefile
from export_infantry_pe_evidence import EXPECTED_SHA256


def main():
    output=Path('log/gamemd_gattling_direct_reference_scan_20261111.json')
    if output.exists():raise FileExistsError(output)
    raw=Path('gamemd.exe').read_bytes();digest=hashlib.sha256(raw).hexdigest()
    assert digest==EXPECTED_SHA256
    pe=pefile.PE(data=raw,fast_load=True);base=pe.OPTIONAL_HEADER.ImageBase
    targets={0x70DE70,0x70E000};references=[];sections=[]
    known={0x73708A,0x44B1C6,0x44B21D,0x44B6EF,0x71B10B,0x4496DA,0x7370A9,0x737116,0x44B12C,0x44B26C,0x44B2AC}
    for section in pe.sections:
        if not section.Characteristics&0x20000000:continue
        data=section.get_data();name=section.Name.rstrip(b'\0').decode('ascii')
        sections.append(dict(name=name,raw_bytes=len(data),va=hex(base+section.VirtualAddress)))
        for i in range(len(data)-4):
            if data[i] not in (0xE8,0xE9):continue
            va=base+section.VirtualAddress+i
            target=(va+5+struct.unpack_from('<i',data,i+1)[0])&0xFFFFFFFF
            if target in targets:
                references.append(dict(va=hex(va),target=hex(target),opcode=hex(data[i]),section=name,
                                       bytes=data[i:i+5].hex(),present_in_ghidra_xrefs=va in known))
    with output.open('x',encoding='utf-8')as f:
        json.dump(dict(binary_sha256=digest,sections=sections,candidates=references,
                       limitations=['Scans every raw executable-section byte, including embedded data and instruction interiors.',
                                    'Only E8/E9 rel32, not indirect dispatch or other instruction forms.',
                                    'Matching bytes do not prove instruction boundary, reachability or runtime execution.']),f,indent=2)
    print(json.dumps(dict(output=str(output),candidates=len(references),new=[x for x in references if not x['present_in_ghidra_xrefs']])))


if __name__=='__main__':main()
