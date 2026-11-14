"""Bind CRC metadata register meanings to EXE359 upstream instructions."""
import argparse
import hashlib
import json
from pathlib import Path
import capstone
import pefile


def audit(path):
    raw=Path(path).read_bytes()
    digest=hashlib.sha256(raw).hexdigest()
    if digest!='0dfbfdcb8404f5c43f8689c600f6231adf133399b7d7601d37dda26405a5edba':
        raise ValueError('Unsupported EXE')
    p=pefile.PE(data=raw)
    start,end=0x64C6B8,0x64C6F8
    decoder=capstone.Cs(capstone.CS_ARCH_X86,capstone.CS_MODE_32)
    instructions=list(decoder.disasm(p.get_data(start-0x400000,end-start),start))
    cursor=start
    for i in instructions:
        if i.address!=cursor: raise ValueError('Decode gap')
        cursor+=i.size
    if cursor!=end: raise ValueError('Incomplete decode')
    by_address={i.address:(i.mnemonic,i.op_str) for i in instructions}
    assert by_address[0x64C6CC]==('mov','dl, byte ptr [eax + eax*2 + 0x8b4211]')
    assert by_address[0x64C6D3]==('mov','esi, dword ptr [eax + eax*2 + 0x8b4207]')
    assert by_address[0x64C6E2]==('mov','edx, dword ptr [esi*4 + 0xb04474]')
    assert by_address[0x64C6E9]==('mov','esi, dword ptr [eax + eax*2 + 0x8b420b]')
    assert by_address[0x64C6F0]==('cmp','edx, esi')
    return dict(sha256=digest,kind='static-upstream-register-provenance',
        instructions=[dict(address=hex(i.address),bytes=i.bytes.hex(),mnemonic=i.mnemonic,operands=i.op_str) for i in instructions],
        bindings=dict(event_pointer='0x8B4204 + EAX*3',event_frame_offset=3,remote_crc_offset=7,
                      delay_offset=13,local_crc='EDX loaded from 0xB04474 indexed by low 8 bits of event_frame-delay',
                      remote_crc='ESI loaded from event+7'),
        limitations=['Static register provenance only; not a real mismatching multiplayer packet.',
                     'No proof of packet authenticity, earliest simulation divergence or multiplayer compatibility.'])


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--exe',default='gamemd.exe')
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    result=audit(args.exe)
    with args.output.open('x',encoding='utf-8') as stream:json.dump(result,stream,indent=2)
    print(args.output)
