"""Read original PE slots; never execute or modify the game."""
import hashlib
import json
from pathlib import Path
import struct

import pefile


def main():
    source = Path('gamemd.exe')
    raw = source.read_bytes()
    pe = pefile.PE(data=raw)
    base = pe.OPTIONAL_HEADER.ImageBase
    tables = {'InfantryType': 0x7EB610, 'BuildingType': 0x7E4570,
              'UnitType': 0x7F6218, 'AircraftType': 0x7E2868}
    rows = []
    for name, table in tables.items():
        slots = []
        for slot in (0x2C, 0x40):
            address = struct.unpack('<I', pe.get_data(table + slot - base, 4))[0]
            code = pe.get_data(address - base, 7)
            slots.append({'slot': hex(slot), 'target': hex(address), 'bytes': code.hex()})
        rows.append({'type_candidate': name, 'vtable': hex(table), 'slots': slots})
    result = {'path': str(source.resolve()), 'sha256': hashlib.sha256(raw).hexdigest(),
              'image_base': hex(base), 'rows': rows,
              'scope': 'Static PE reads. Table names seeded from yrpp4ida.h; no runtime reachability proof.'}
    target = Path('log/re_factory_type_index_20261113.json')
    target.write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
    print(target)


if __name__ == '__main__':
    main()
