"""Read-only checks for animation attribution research; installs no hooks.

Run: conda run -n waw2 python -B tests/np2/verify_animation_sites.py gamemd_359.exe
"""
import argparse
import hashlib
import struct
from pathlib import Path


# Whole instructions observed in NPSE 359, not a declaration of compatibility
# with an arbitrary executable that happens to match one hook.
SITES = {
    'damage_house_is_null': (0x424604, '6a006a01'),
    'damage_invoker_is_null': (0x42463A, '526a00518bceff50488bc88bd5e8344c0600'),
    'impact_animation_constructor': (0x469C93, 'e80882fbff85c0756a'),
    'animation_ctor_extension_candidate': (0x4226F6, '8b8684010000'),
    'animation_dtor_extension_candidate': (0x422967, '8b86c8000000'),
    'trailer_allocation': (0x4242E1, '68c8010000'),
    'trailer_constructor': (0x42431D, 'e87edbffff8b0de0718800'),
    'd0_initialization': (0x421EF4, '8986d0000000'),
    'd0_crc_contribution': (0x42543A, '8b96d00000008bcf52e808c90700'),
    'load_entry': (0x425280, '8b442408568b742408575056e8ef0b1d00'),
    'load_house_swizzle': (0x42531F, '8d8680010000506810c1b000e8109f2a00'),
    'save_delegate': (0x4253EF, '8b5424148b442410525056e821affeff'),
    'fetch_id': (0x410220, '8b4424048b400cc20400'),
    'scenario_next_id': (0x68BCB0, '8b811402000040898114020000c3'),
    'infantry_index_key': (0x517BCA, '8d460450e84d86efff89442414'),
    'infantry_index_value': (0x517C95, '8b1540e8b0008974ca04'),
    'infantry_remove_index_count': (0x517F59, '8b3d40e8b0004833c9a344e8b000'),
}


def verify(path):
    import pefile
    data = Path(path).read_bytes()
    pe = pefile.PE(data=data)
    failures = []
    print('SHA256', hashlib.sha256(data).hexdigest())
    offset = pe.get_offset_from_rva(0x7E3354-pe.OPTIONAL_HEADER.ImageBase)
    vtable = struct.unpack_from('<14I', data, offset)
    for slot, target in ((5, 0x425280), (6, 0x4253B0), (13, 0x425410)):
        print('animation vtable slot', slot, hex(vtable[slot]))
        if vtable[slot] != target:
            failures.append('vtable_' + str(slot))
    for name, (va, encoded) in SITES.items():
        expected = bytes.fromhex(encoded)
        offset = pe.get_offset_from_rva(va-pe.OPTIONAL_HEADER.ImageBase)
        actual = data[offset:offset+len(expected)]
        matches = actual == expected
        print(name, hex(va), 'MATCH' if matches else 'MISMATCH', actual.hex())
        if not matches:
            failures.append(name)
    for va, expected_target in ((0x469C93, 0x421EA0), (0x424647, 0x489280),
                                (0x425443, 0x4A1D50), (0x42431D, 0x421EA0)):
        offset = pe.get_offset_from_rva(va-pe.OPTIONAL_HEADER.ImageBase)
        target = va+5+struct.unpack_from('<i', data, offset+1)[0]
        if data[offset] != 0xE8 or target != expected_target:
            failures.append('call_' + hex(va))
        print('call', hex(va), '->', hex(target))
    return failures


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('image', type=Path)
    args = parser.parse_args()
    raise SystemExit(bool(verify(args.image)))
