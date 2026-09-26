"""Verify NPSE-specific radiation evidence; does not install a patch."""
import argparse
import hashlib
from pathlib import Path
import struct

import pefile


SITES = {
    'bullet_allocate': (0x4691B3, '6a78e85dfc3500'),
    'unused_helper_allocate': (0x46ADFE, '6a78e812e03500'),
    'class_factory_allocate': (0x6C133C, '6a78e8d47a1000'),
    'object_size': (0x65B3A0, 'b878000000c3'),
    'constructor_npse_detour': (0x65B243, 'e9f07f530090'),
    'constructor_weapon_zero': (0xB93238, '8946748b0dd84bb000e90380acff'),
    'bullet_weapon_store': (0xB95000, 'e8cb64acff8b8630010000894774e9d3418dff'),
    'cell_radsite_select': (0xB94CE2, '8b874c01000085c00f844b5994ff8b1081fa10087f00'),
    'weapon_damage_factor': (0xB9324C, '8b7f7485ff740edc8f740100008bbf90010000'),
    'receive_damage_null_invoker': (0x4DA61A, '8b066a015353578d54242453528bceff906c010000'),
    'load_weapon_swizzle': (0xB9684E, '8d5674526810c1b000e8e489b3ffe9de4bacff'),
    'save_delegate': (0x65B45C, '505152e8bc4edbffc20c00'),
    'crc_base_only': (0x65B3B0, '8b44240450e85650dbffc20400'),
    # Native raw loader gets byte count from the current object's virtual Size.
    'load_size_and_read': (0x4103C3, '6a008bceff5030505657ff550c'),
}


def verify(path):
    data = Path(path).read_bytes()
    pe = pefile.PE(data=data)
    print('SHA256', hashlib.sha256(data).hexdigest())
    failures = []
    for name, (va, encoded) in SITES.items():
        offset = pe.get_offset_from_rva(va-pe.OPTIONAL_HEADER.ImageBase)
        expected = bytes.fromhex(encoded)
        matches = data[offset:offset+len(expected)] == expected
        print(name, hex(va), 'MATCH' if matches else 'MISMATCH')
        if not matches:
            failures.append(name)
    offset = pe.get_offset_from_rva(0x7F0810-pe.OPTIONAL_HEADER.ImageBase)
    for slot, target in ((5, 0x65B3D0), (6, 0x65B450), (12, 0x65B3A0), (13, 0x65B3B0)):
        if struct.unpack_from('<I', data, offset+4*slot)[0] != target:
            failures.append('vtable_%d' % slot)
    return failures


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('image', type=Path)
    args = parser.parse_args()
    raise SystemExit(bool(verify(args.image)))
