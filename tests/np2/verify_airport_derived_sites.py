"""Verify Aircraft/Building command dispatch sites delegate to base Radio code."""
from pathlib import Path
import argparse
import pefile

SITES = {
    'aircraft_receive': (0x419143, '5552'),
    'aircraft_to_foot': (0x419147, 'e864fe0b00'),
    'building_receive': (0x43c300, '52'),
    'building_to_techno': (0x43c305, 'e8a6872b00'),
    'techno_receive': (0x6f4ab0, '83'),
    'radio_send': (0x65aaa0, '8b'),
}


def main(path):
    data = path.read_bytes(); pe = pefile.PE(data=data); failures = []
    for name, (va, hex_bytes) in SITES.items():
        off = pe.get_offset_from_rva(va - pe.OPTIONAL_HEADER.ImageBase)
        expected = bytes.fromhex(hex_bytes); actual = data[off:off+len(expected)]
        ok = actual == expected
        print(name, hex(va), 'MATCH' if ok else 'MISMATCH', actual.hex())
        if not ok: failures.append(name)
    return failures


if __name__ == '__main__':
    p = argparse.ArgumentParser(); p.add_argument('image', type=Path)
    raise SystemExit(bool(main(p.parse_args().image)))
