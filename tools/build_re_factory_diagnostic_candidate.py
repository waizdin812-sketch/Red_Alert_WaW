"""Build an isolated EXE359 diagnostic-guard candidate; never installs it."""
from __future__ import annotations
import argparse
import hashlib
import json
import struct
from pathlib import Path
import pefile
from export_infantry_pe_evidence import EXPECTED_SHA256
from prototype_factory_diagnostic_guard import HOOK, MESSAGE, payload, relative


def align(value, boundary):
    return (value + boundary - 1) // boundary * boundary


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input',type=Path,default=Path('gamemd.exe'))
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    if args.output.exists():parser.error(f'Refusing to overwrite {args.output}')
    raw=args.input.read_bytes();digest=hashlib.sha256(raw).hexdigest()
    if digest!=EXPECTED_SHA256:raise ValueError(f'Unexpected input EXE SHA256: {digest}')
    pe=pefile.PE(data=raw,fast_load=True);o=pe.OPTIONAL_HEADER;fh=pe.FILE_HEADER
    if o.Magic!=0x10b:raise ValueError('Only PE32 is supported')
    if (fh.Characteristics & 0x0001) == 0 or o.DllCharacteristics & 0x0040:
        raise ValueError('Position-fixed EXE without dynamic-base relocations is required')
    if o.DATA_DIRECTORY[5].VirtualAddress or o.DATA_DIRECTORY[5].Size:
        raise ValueError('Relocation directory is not supported by this fixed-address payload')
    file_align=o.FileAlignment;section_align=o.SectionAlignment
    table=pe.DOS_HEADER.e_lfanew+4+20+fh.SizeOfOptionalHeader
    new_header=table+fh.NumberOfSections*40
    if new_header+40>o.SizeOfHeaders:raise ValueError('No section-header room')
    if o.DATA_DIRECTORY[4].VirtualAddress or o.DATA_DIRECTORY[4].Size:
        raise ValueError('Signed input is not supported')
    hook_offset=pe.get_offset_from_rva(HOOK-o.ImageBase)
    displaced=bytes.fromhex('8b4e5883c410')
    if raw[hook_offset:hook_offset+len(displaced)]!=displaced:
        raise ValueError('Diagnostic hook bytes changed')
    max_va=max(s.VirtualAddress+max(s.Misc_VirtualSize,s.SizeOfRawData) for s in pe.sections)
    new_va=align(max_va,section_align)
    raw_ptr=align(len(raw),file_align)
    runtime_va=o.ImageBase+new_va
    message_va=runtime_va+0x100
    code=payload(runtime_va,message_va)
    data=bytearray(max(0x180,len(code)))
    data[:len(code)]=code
    msg=b'[WAW RE] Factory.Object=NULL; object metadata skipped; CRC semantics unchanged\r\n\0'
    message_offset=message_va-runtime_va
    data[message_offset:message_offset+len(msg)]=msg
    raw_size=align(len(data),file_align)
    new_section=b'.wawdiag'+struct.pack('<IIIIIIHHI',len(data),new_va,raw_size,raw_ptr,0,0,0,0,0x60000020)
    image=bytearray(raw)
    image.extend(bytes(raw_ptr-len(image)))
    image.extend(data)
    image.extend(bytes(raw_size-len(data)))
    image[new_header:new_header+40]=new_section
    struct.pack_into('<H',image,pe.DOS_HEADER.e_lfanew+4+2,fh.NumberOfSections+1)
    size_of_image=align(new_va+len(data),section_align)
    struct.pack_into('<I',image,pe.DOS_HEADER.e_lfanew+4+20+56,size_of_image)
    jmp=relative(b'\xe9',HOOK,runtime_va)+b'\x90'
    image[hook_offset:hook_offset+len(jmp)]=jmp
    struct.pack_into('<I',image,pe.DOS_HEADER.e_lfanew+4+20+64,0)
    candidate=pefile.PE(data=bytes(image),fast_load=False)
    if candidate.FILE_HEADER.NumberOfSections!=fh.NumberOfSections+1:
        raise AssertionError('Section count verification failed')
    section=next(s for s in candidate.sections if s.Name.rstrip(b'\0')==b'.wawdiag')
    if section.VirtualAddress!=new_va or section.PointerToRawData!=raw_ptr:
        raise AssertionError('New section mapping verification failed')
    if bytes(candidate.get_data(HOOK-o.ImageBase,len(jmp)))!=jmp:
        raise AssertionError('Hook write verification failed')
    if bytes(candidate.get_data(new_va,len(code)))!=code:
        raise AssertionError('Payload mapping verification failed')
    hook_target=HOOK+5+struct.unpack_from('<i',jmp,1)[0]
    if hook_target!=o.ImageBase+section.VirtualAddress:
        raise AssertionError(f'Hook target {hook_target:#x} is outside the new section')
    if bytes(candidate.get_data(message_va-o.ImageBase,len(msg)))!=msg:
        raise AssertionError('Runtime message address does not map to embedded message')
    struct.pack_into('<I',image,pe.DOS_HEADER.e_lfanew+4+20+64,pefile.PE(data=bytes(image)).generate_checksum())
    args.output.parent.mkdir(parents=True,exist_ok=True)
    with args.output.open('xb') as f:f.write(image)
    final=pefile.PE(str(args.output),fast_load=True)
    result={'input_sha256':digest,'candidate_sha256':hashlib.sha256(image).hexdigest(),
            'output':str(args.output),'hook_va':hex(HOOK),'hook_file_offset':hex(hook_offset),
            'hook_bytes':jmp.hex(),'section_va':hex(new_va),'section_file_offset':hex(raw_ptr),
            'payload_size':len(data),'section_raw_size':raw_size,'size_of_image':hex(size_of_image),
            'checksum':hex(final.OPTIONAL_HEADER.CheckSum),
            'message':msg.decode('ascii').rstrip('\0\r\n'),
            'limitations':['Candidate is for isolated controlled testing; not installed or multiplayer-validated.',
                           'Only 4CA430 null-object diagnostic crash is guarded; this does not record the original RE cause.',
                           'Uses the current EXE logger and preserves a two-slot stack shape at the CRC continuation.',
                           'No pre-RE rolling event history, crash-resistant capture, or second-client compatibility proof.']}
    manifest=args.output.with_suffix(args.output.suffix+'.json')
    if manifest.exists():raise FileExistsError(manifest)
    with manifest.open('x',encoding='utf-8') as f:json.dump(result,f,indent=2)
    print(json.dumps({'output':str(args.output),'candidate_sha256':result['candidate_sha256'],
                      'hook_bytes':jmp.hex(),'section_va':hex(new_va)}))


if __name__=='__main__':main()
