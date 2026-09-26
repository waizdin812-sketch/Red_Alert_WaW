"""Read-only displacement candidates; these are NOT object-type proofs.

Linear decoding can miss instructions behind embedded data. Every-byte mode
finds additional candidates, including false instructions inside real ones.
Use confirmed control-flow disassembly before treating a result as evidence.
"""
import argparse
from pathlib import Path

import capstone
import pefile
from capstone.x86 import X86_OP_MEM, X86_REG_ESP


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('image', type=Path)
    parser.add_argument('--start', type=lambda s: int(s, 0), required=True)
    parser.add_argument('--end', type=lambda s: int(s, 0), required=True)
    parser.add_argument('--field', type=lambda s: int(s, 0), action='append',
                        default=None)
    args = parser.parse_args()
    fields = args.field or [0xD0, 0x180]
    data = args.image.read_bytes()
    pe = pefile.PE(data=data)
    cs = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
    cs.detail = True
    seen = set()
    for section in pe.sections:
        if not section.Characteristics & 0x20000000:
            continue
        base = pe.OPTIONAL_HEADER.ImageBase + section.VirtualAddress
        raw = section.get_data()
        start = max(0, args.start - base)
        end = min(len(raw), args.end - base)
        for index in range(start, end):
            # disp32 occupies four bytes, so skip most offsets cheaply.
            chunk = raw[index:index + 15]
            if not any(value.to_bytes(4, 'little') in chunk for value in fields):
                continue
            for ins in cs.disasm(chunk, base + index, count=1):
                for op in ins.operands:
                    if (op.type == X86_OP_MEM and op.mem.disp in fields
                            and op.mem.base not in (0, X86_REG_ESP)):
                        if ins.address not in seen:
                            print(f'{ins.address:#010x} {ins.bytes.hex()} '
                                  f'{ins.mnemonic} {ins.op_str}')
                            seen.add(ins.address)
    print(f'{len(seen)} candidates; instruction boundaries and object types unproven')


if __name__ == '__main__':
    main()
