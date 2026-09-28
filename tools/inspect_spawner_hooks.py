from pathlib import Path
import sys
import struct

import pefile


DLL = Path(sys.argv[1] if len(sys.argv) > 1 else 'CnCNet-Spawner.dll')
TARGETS = {0x006BD7C5, 0x006BD7CB, 0x006BD7DC}

pe = pefile.PE(str(DLL), fast_load=False)
base = pe.OPTIONAL_HEADER.ImageBase
print(f'image base: 0x{base:08X}')
for sec in pe.sections:
    name = sec.Name.rstrip(b'\x00').decode('ascii', 'ignore')
    if 'syhks' not in name.lower():
        continue
    data = sec.get_data()
    print(f'section {name}: VA=0x{sec.VirtualAddress:X} raw=0x{sec.PointerToRawData:X} size=0x{len(data):X}')
    for off in range(0, len(data) - 15, 4):
        addr, size, name_ptr, _reserved = struct.unpack_from('<IIII', data, off)
        if addr not in TARGETS or not (base <= name_ptr < base + pe.OPTIONAL_HEADER.SizeOfImage):
            continue
        rva = name_ptr - base
        try:
            raw = pe.get_memory_mapped_image()[rva:]
            hook_name = raw.split(b'\x00', 1)[0].decode('ascii', 'ignore')
        except Exception:
            hook_name = '<unreadable>'
        print(f'offset=0x{off:X} target=0x{addr:08X} size={size} name_ptr=0x{name_ptr:08X} name={hook_name!r}')
