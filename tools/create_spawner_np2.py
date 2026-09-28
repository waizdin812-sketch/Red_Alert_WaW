from pathlib import Path
import shutil
import struct

import pefile


SOURCE = Path('CnCNet-Spawner.ddll')
OUTPUT = Path('CnCNet-Spawner-NP2.dll')
TARGETS = {0x006BD7DC}

shutil.copy2(SOURCE, OUTPUT)
pe = pefile.PE(str(OUTPUT), fast_load=False)
changed = []
for section in pe.sections:
    name = section.Name.rstrip(b'\x00').decode('ascii', 'ignore')
    if name.lower() != '.syhks00':
        continue
    raw = bytearray(section.get_data())
    for offset in range(0, len(raw) - 11, 4):
        address, size, name_ptr = struct.unpack_from('<III', raw, offset)
        if address in TARGETS:
            record = raw[offset:offset + 16]
            # Remove the record entirely. A zero-length entry is still
            # dispatched by Syringe and breaks the game's bootstrap MIX path.
            raw[offset:offset + 16] = b'\x00' * 16
            file_offset = section.PointerToRawData + offset
            changed.append((file_offset, address, size, name_ptr, record))
    with OUTPUT.open('r+b') as stream:
        stream.seek(section.PointerToRawData)
        stream.write(raw)

if len(changed) != 1:
    raise RuntimeError(f'expected exactly one target record, found {len(changed)}')

print(f'created {OUTPUT}')
for file_offset, address, size, name_ptr, record in changed:
    print(f'removed .syhks00 record at file offset 0x{file_offset:X}: '
          f'target=0x{address:08X}, size={size}, name_ptr=0x{name_ptr:08X}')
