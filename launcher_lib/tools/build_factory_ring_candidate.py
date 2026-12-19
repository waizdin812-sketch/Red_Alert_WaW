"""Build an isolated fixed-image EXE with Factory ring instrumentation."""
import argparse
import hashlib
import json
import struct
from pathlib import Path

import pefile
from prototype_factory_ring import payload
from probe_factory_ring_hooks import SITES, trampoline, relative, restart_exit_trampoline, constructor_exit_trampoline
from prototype_factory_ring_dump import payload as dump_payload, IAT
from re_mismatch_metadata import trampoline as mismatch_trampoline
from prototype_factory_diagnostic_guard import payload as guard_payload


def align(v, a): return (v + a - 1) // a * a


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--sync-dump', action='store_true')
    parser.add_argument('--sync-trigger', choices=('report-entry','mismatch-selector'),
                        default='report-entry',
                        help='mismatch-selector exports before either native report branch')
    parser.add_argument('--restart-exit', action='store_true')
    parser.add_argument('--constructor-exit', action='store_true')
    parser.add_argument('--guard-null-diagnostic',action='store_true',
                        help='ISOLATED TEST: skip null product metadata in Factory diagnostic')
    parser.add_argument('--selftest-dump', action='store_true',
                        help='ISOLATED TEST ONLY: export once on first production completion')
    args = parser.parse_args()
    if args.selftest_dump and not args.sync_dump:
        parser.error('--selftest-dump requires --sync-dump')
    if args.sync_trigger != 'report-entry' and not args.sync_dump:
        parser.error('--sync-trigger requires --sync-dump')
    manifest = args.output.with_suffix(args.output.suffix + '.json')
    if args.output.resolve() == Path('gamemd.exe').resolve():
        parser.error('Production executable cannot be the output')
    if args.output.exists() or manifest.exists():
        parser.error('Output or manifest already exists')
    raw = Path('gamemd.exe').read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    if digest != '0dfbfdcb8404f5c43f8689c600f6231adf133399b7d7601d37dda26405a5edba':
        raise ValueError('Unsupported input image')
    p = pefile.PE(data=raw)
    o, f = p.OPTIONAL_HEADER, p.FILE_HEADER
    if o.Magic != 0x10B or o.ImageBase != 0x400000 or not f.Characteristics & 1:
        raise ValueError('Expected fixed PE32 image')
    if o.DllCharacteristics & 0x40 or any(o.DATA_DIRECTORY[i].Size or
            o.DATA_DIRECTORY[i].VirtualAddress for i in (4, 5)):
        raise ValueError('Relocatable or signed images are unsupported')
    table = p.DOS_HEADER.e_lfanew + 24 + f.SizeOfOptionalHeader
    sh = table + 40 * f.NumberOfSections
    if sh + 40 > min(o.SizeOfHeaders, min(s.PointerToRawData for s in p.sections if s.SizeOfRawData)):
        raise ValueError('Insufficient section header room')
    if any(raw[sh:sh + 40]):
        raise ValueError('Section-header padding is occupied')
    rva = align(max(s.VirtualAddress + max(s.Misc_VirtualSize, s.SizeOfRawData)
                    for s in p.sections), o.SectionAlignment)
    va = o.ImageBase + rva
    header, records, capacity = va + 0x1000, va + 0x2000, 4096
    virtual_size = 0x2000 + capacity * 32
    blob = bytearray(0x1000)
    writer = payload(header, records, capacity)
    blob[:len(writer)] = writer
    hooks = []
    image = bytearray(raw)
    for index, (site, kind, name, hexbytes) in enumerate(SITES):
        displaced = bytes.fromhex(hexbytes)
        off = p.get_offset_from_rva(site - o.ImageBase)
        if raw[off:off + len(displaced)] != displaced:
            raise ValueError(f'Hook bytes changed: {site:#x}')
        address = va + 0x200 + index * 0x100
        once = (va + 0x600, va + 0xF84) if args.selftest_dump and kind == 3 else None
        code = trampoline(address, va, kind, displaced, site + len(displaced), once_dump=once)
        if len(code) > 0x100:
            raise ValueError('Trampoline overlaps next slot')
        blob[address - va:address - va + len(code)] = code
        patch = relative(b'\xe9', site, address) + b'\x90' * (len(displaced) - 5)
        image[off:off + len(patch)] = patch
        hooks.append(dict(site=hex(site), kind=kind, name=name, trampoline=hex(address),
                          original=hexbytes, patch=patch.hex()))
    if args.restart_exit:
        site = 0x4CA611
        displaced = bytes.fromhex('5f5ec39090')
        off = p.get_offset_from_rva(site - o.ImageBase)
        if raw[off:off + 5] != displaced:
            raise ValueError('Restart exit bytes changed')
        address = va + 0x100
        code = restart_exit_trampoline(address, va)
        if len(code) > 0x100: raise ValueError('Exit trampoline exceeds slot')
        blob[0x100:0x100 + len(code)] = code
        patch = relative(b'\xe9', site, address)
        image[off:off + 5] = patch
        hooks.append(dict(site=hex(site), kind=5, name='restart-exit',
            trampoline=hex(address), original=displaced.hex(), patch=patch.hex()))
    if args.constructor_exit:
        site, address = 0x4C99FB, va + 0xE00
        displaced = bytes.fromhex('8bc65e5b83c40c')
        off = p.get_offset_from_rva(site - o.ImageBase)
        if raw[off:off + len(displaced)] != displaced:
            raise ValueError('Constructor exit bytes changed')
        code = constructor_exit_trampoline(address, va)
        if len(code) > 0x100: raise ValueError('Constructor trampoline exceeds slot')
        blob[0xE00:0xE00 + len(code)] = code
        patch = relative(b'\xe9', site, address) + b'\x90' * 2
        image[off:off + 7] = patch
        hooks.append(dict(site=hex(site), kind=6, name='constructor-exit',
            trampoline=hex(address), original=displaced.hex(), patch=patch.hex()))
    dump_meta = None
    mismatch_meta = None
    if args.sync_dump and args.sync_trigger == 'mismatch-selector':
        site,address,metadata=0x64C6F0,va+0x1100,header+16
        original=bytes.fromhex('3bd60f8569050000')
        off=p.get_offset_from_rva(site-o.ImageBase)
        if raw[off:off+len(original)]!=original: raise ValueError('CRC comparison changed')
        code=mismatch_trampoline(address,metadata)
        # Space after the ring header and metadata, before records.
        if len(code)>0x100: raise ValueError('Mismatch bridge exceeds reserved slot')
        blob.extend(bytes(0x1200-len(blob)))
        blob[0x1100:0x1100+len(code)]=code
        patch=relative(b'\xe9',site,address)+b'\x90'*3
        image[off:off+len(patch)]=patch
        hooks.append(dict(site=hex(site),name='first-mismatch-metadata',kind=None,
                          original=original.hex(),patch=patch.hex(),trampoline=hex(address)))
        mismatch_meta=dict(address=hex(metadata),size=40,commit=1,scope='First observed unequal CRC comparison')
    if args.sync_dump:
        imports = {x.name.decode(): x.address for dll in p.DIRECTORY_ENTRY_IMPORT
                   for x in dll.imports if x.name}
        names = dict(create='CreateFileA', write='WriteFile', flush='FlushFileBuffers',
                     close='CloseHandle', get_error='GetLastError', set_error='SetLastError',
                     pid='GetCurrentProcessId', ticks='GetTickCount')
        if any(imports.get(names[key]) != value for key, value in IAT.items()):
            raise ValueError('Dump IAT identity mismatch')
        sync, displaced = ((0x64CC61, bytes.fromhex('a08048b000'))
                           if args.sync_trigger == 'mismatch-selector' else
                           (0x64DEA0, bytes.fromhex('558bec83e4f8')))
        off = p.get_offset_from_rva(sync - o.ImageBase)
        if raw[off:off + len(displaced)] != displaced:
            raise ValueError('SYNC entry changed')
        dump_va, bridge_va, filename = va + 0x600, va + 0xC00, va + 0xD00
        start, scratch = header - 64, va + 0xF80
        length = records + capacity * 32 - start
        code = dump_payload(dump_va, filename, start, length, scratch, unique_name=True)
        if len(code) > 0x600:
            raise ValueError('Dump code exceeds slot')
        blob[0x600:0x600 + len(code)] = code
        bridge = relative(b'\xe8', bridge_va, dump_va) + displaced
        bridge += relative(b'\xe9', bridge_va + len(bridge), sync + len(displaced))
        blob[0xC00:0xC00 + len(bridge)] = bridge
        path = b'WAW_FACTORY_00000000_00000000.bin\0'
        blob[0xD00:0xD00 + len(path)] = path
        # 64-byte file header, then runtime ring header and page padding/records.
        magic = b'WAWFTST\0' if args.selftest_dump else b'WAWFRNG\0'
        file_header = struct.pack('<8s6I32s', magic, 2 if mismatch_meta else 1, capacity, 32,
                                  64, records - start, length, bytes.fromhex(digest))
        blob[0xFC0:0x1000] = file_header
        patch = relative(b'\xe9', sync, bridge_va) + b'\x90' * (len(displaced)-5)
        image[off:off + len(patch)] = patch
        dump_meta = dict(site=hex(sync), original=displaced.hex(), patch=patch.hex(),
                         trigger=args.sync_trigger,
                         bridge=hex(bridge_va), writer=hex(dump_va), filename=hex(filename),
                         buffer=hex(start), length=length, scratch=hex(scratch))
    guard_meta=None
    if args.guard_null_diagnostic:
        site,address,message=0x4CA452,va+0x1200,va+0x1300
        displaced=bytes.fromhex('8b4e5883c410')
        off=p.get_offset_from_rva(site-o.ImageBase)
        if raw[off:off+len(displaced)]!=displaced:raise ValueError('Diagnostic guard bytes changed')
        code=guard_payload(address,message)
        text=b'[WAW RE] Factory.Object=NULL; metadata skipped; mismatch remains unresolved\r\n\0'
        if len(code)>0x100:raise ValueError('Guard overlaps message')
        blob.extend(bytes(max(0,0x1300+len(text)-len(blob))))
        blob[0x1200:0x1200+len(code)]=code
        blob[0x1300:0x1300+len(text)]=text
        patch=relative(b'\xe9',site,address)+b'\x90'
        image[off:off+len(patch)]=patch
        hooks.append(dict(site=hex(site),name='null-product-diagnostic-guard',kind=None,
                          original=displaced.hex(),patch=patch.hex(),trampoline=hex(address)))
        guard_meta=dict(site=hex(site),payload=hex(address),message=hex(message),
                        scope='Null product metadata only; no repair of first mismatch')
    ptr = align(len(raw), o.FileAlignment)
    raw_size = align(len(blob), o.FileAlignment)
    image.extend(bytes(ptr - len(image)))
    image.extend(blob)
    image.extend(bytes(raw_size - len(blob)))
    image[sh:sh + 40] = b'.wawrec\0' + struct.pack('<IIIIIIHHI', virtual_size,
        rva, raw_size, ptr, 0, 0, 0, 0, 0xE0000060)
    struct.pack_into('<H', image, p.DOS_HEADER.e_lfanew + 6, f.NumberOfSections + 1)
    opt = p.DOS_HEADER.e_lfanew + 24
    struct.pack_into('<I', image, opt + 56, align(rva + virtual_size, o.SectionAlignment))
    struct.pack_into('<I', image, opt + 64, 0)
    struct.pack_into('<I', image, opt + 64, pefile.PE(data=bytes(image)).generate_checksum())
    check = pefile.PE(data=bytes(image))
    section = check.sections[-1]
    assert section.Name.rstrip(b'\0') == b'.wawrec'
    assert section.Misc_VirtualSize == virtual_size
    assert check.get_data(rva, len(writer)) == writer
    for hook in hooks:
        assert check.get_data(int(hook['site'], 16) - o.ImageBase,
                              len(bytes.fromhex(hook['patch']))) == bytes.fromhex(hook['patch'])
    result = dict(input_sha256=digest, candidate_sha256=hashlib.sha256(image).hexdigest(),
        writer=hex(va), header=hex(header), records=hex(records), capacity=capacity,
        virtual_size=virtual_size, hooks=hooks,
        sync_dump=dump_meta,
        mismatch_metadata=mismatch_meta,
        null_diagnostic_guard=guard_meta,
        selftest_dump=bool(args.selftest_dump),
        limitations=['Isolated experimental candidate; SYNC dump included only when requested.',
                     'Records Factory entry state only; no events or lifecycle generation IDs.',
                     'Single-thread writer; writable executable experimental section.',
                     'No Windows loader, Syringe, NP2 or multiplayer validation. Not for player deployment.'])
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open('xb') as stream: stream.write(image)
    with manifest.open('x', encoding='utf-8') as stream: json.dump(result, stream, indent=2)
    print(json.dumps(dict(output=str(args.output), sha256=result['candidate_sha256'])))


if __name__ == '__main__':
    main()
