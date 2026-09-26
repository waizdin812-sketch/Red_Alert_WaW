"""Find candidate direct x86 call/jump references in executable PE sections.

Byte-pattern candidates are NOT proof of instruction boundaries. Confirm each
candidate by disassembling from a known function/basic-block entry.
"""
import argparse
import struct
from pathlib import Path

import pefile


def references(path, targets):
    data = Path(path).read_bytes()
    pe = pefile.PE(data=data)
    base = pe.OPTIONAL_HEADER.ImageBase
    targets = set(targets)
    for section in pe.sections:
        if not section.Characteristics & 0x20000000:
            continue
        raw = section.get_data()
        for offset in range(len(raw) - 4):
            if raw[offset] not in (0xE8, 0xE9):
                continue
            va = base + section.VirtualAddress + offset
            target = (va + 5 + struct.unpack_from('<i', raw, offset + 1)[0]) & 0xFFFFFFFF
            if target in targets:
                yield va, 'call' if raw[offset] == 0xE8 else 'jmp', target


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('image', type=Path)
    parser.add_argument('targets', type=lambda s: int(s, 0), nargs='+')
    args = parser.parse_args()
    for va, kind, target in references(args.image, args.targets):
        print('CANDIDATE', hex(va), kind, hex(target))
