"""Attribute exact official/NP2 differences; never load either DLL."""
import hashlib
import json
from pathlib import Path
import capstone
import pefile
import struct

ROOT = Path(__file__).resolve().parents[1]

def compare(a, b):
    left, right = a.read_bytes(), b.read_bytes()
    if len(left) != len(right):
        raise ValueError('Different lengths; aligned byte comparison is insufficient')
    pe = pefile.PE(data=left)
    decoder = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
    spans = []
    for i, (x, y) in enumerate(zip(left, right)):
        if x == y:
            continue
        if spans and spans[-1][1] == i:
            spans[-1][1] = i + 1
        else:
            spans.append([i, i+1])
    changes = []
    def hooks(data):
        image = pefile.PE(data=data)
        section = next(s for s in image.sections if s.Name.rstrip(b'\0') == b'.syhks00')
        values = []
        for off in range(section.PointerToRawData, section.PointerToRawData + section.SizeOfRawData, 16):
            address, size, name_ptr = struct.unpack_from('<III', data, off)
            # Syringe admits zero-length declarations; only a null name is padding.
            if not name_ptr:
                continue
            name_off = image.get_offset_from_rva(name_ptr - image.OPTIONAL_HEADER.ImageBase)
            name = data[name_off:name_off+96].split(b'\0', 1)[0].decode('ascii', errors='replace')
            values.append(dict(address=hex(address), size=size, name=name))
        return values
    for start, end in spans:
        section = next((s for s in pe.sections if s.PointerToRawData <= start <
                        s.PointerToRawData+s.SizeOfRawData), None)
        rva = pe.get_rva_from_offset(start)
        record = dict(offset=hex(start), rva=hex(rva), length=end-start,
                      section=section.Name.rstrip(b'\0').decode() if section else 'headers',
                      official=left[start:end].hex(), np2=right[start:end].hex())
        # Byte-window disassembly is supplementary: start need not be an instruction boundary.
        if section is not None and section.Characteristics & 0x20000000:
            record['context_warning'] = 'Unaligned byte window; confirm enclosing function before interpretation'
            for name, data in [('official', left), ('np2', right)]:
                lo = max(section.PointerToRawData, start-16)
                record[name+'_window'] = [f'{i.address:08x} {i.bytes.hex()} {i.mnemonic} {i.op_str}'
                    for i in decoder.disasm(data[lo:min(end+24, len(data))],
                        pe.OPTIONAL_HEADER.ImageBase + pe.get_rva_from_offset(lo))]
        changes.append(record)
    official_hooks, np2_hooks = hooks(left), hooks(right)
    semantic = dict(official_count=len(official_hooks), np2_count=len(np2_hooks),
                    removed=[h for h in official_hooks if h not in np2_hooks],
                    added=[h for h in np2_hooks if h not in official_hooks],
                    zero_length=[h for h in np2_hooks if h['size'] == 0])
    functions = {}
    for label, data in [('official', left), ('np2', right)]:
        image = pefile.PE(data=data)
        functions[label] = {}
        for name, rva, size in [('LoadGame_After', 0x31E0, 0x60),
                                ('InitBootstrapMixFiles_CustomMixes', 0x5D40, 0xF0)]:
            functions[label][name] = [f'{i.address:08x} {i.bytes.hex()} {i.mnemonic} {i.op_str}'
                for i in decoder.disasm(image.get_data(rva, size), image.OPTIONAL_HEADER.ImageBase+rva)]
    return dict(files=[dict(path=str(p),sha256=hashlib.sha256(d).hexdigest())
                       for p,d in [(a,left),(b,right)]],
                changed_bytes=sum(e-s for s,e in spans), changes=changes,
                hooks_official=official_hooks, hooks_np2=np2_hooks, semantic=semantic,
                aligned_functions=functions)

if __name__ == '__main__':
    result = compare(Path('D:/GAME/yuri/Yuris Revenge/Game/CnCNet-Spawner.dll'),
                     ROOT/'CnCNet-Spawner-NP2.dll')
    (ROOT/'doc/spawner_variant_diff.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
    print(json.dumps(dict(changed_bytes=result['changed_bytes'], semantic=result['semantic']),indent=2))
