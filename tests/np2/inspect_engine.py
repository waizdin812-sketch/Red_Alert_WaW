"""Read-only binary evidence for engine patch research (run with waw2)."""
import argparse
import hashlib
from pathlib import Path


def inspect(baseline, comparison):
    import capstone
    import pefile

    a, b = baseline.read_bytes(), comparison.read_bytes()
    for path, data in ((baseline, a), (comparison, b)):
        print(path.name, len(data), hashlib.sha256(data).hexdigest())
    spans = []
    start = None
    for i in range(min(len(a), len(b))):
        if a[i] != b[i]:
            if start is None:
                start = i
        elif start is not None:
            spans.append((start, i))
            start = None
    if start is not None:
        spans.append((start, min(len(a), len(b))))
    print('Differing runs:', len(spans), 'bytes:', sum(y-x for x, y in spans))
    for x, y in spans[:80]:
        print(hex(x), hex(y), a[x:y][:32].hex(), b[x:y][:32].hex())
    cs = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
    for path, data in ((baseline, a), (comparison, b)):
        pe = pefile.PE(data=data)
        print('Disassembly:', path.name)
        for offset, size in ((0x309200, 64), (0x52D960, 72), (0x5307C0, 48), (0x5387B0, 144)):
            va = pe.get_rva_from_offset(offset) + pe.OPTIONAL_HEADER.ImageBase
            print('Difference context at file offset', hex(offset))
            for ins in cs.disasm(data[offset:offset+size], va):
                print(hex(ins.address), ins.mnemonic, ins.op_str)
        for va in (0x4DE839, 0x4D8606, 0x4DB36C, 0x4DBEE7, 0x6F4BB3, 0x4425B6):
            offset = pe.get_offset_from_rva(va-pe.OPTIONAL_HEADER.ImageBase)
            for ins in cs.disasm(data[offset:offset+40], va):
                print(hex(ins.address), ins.mnemonic, ins.op_str)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('baseline', type=Path)
    parser.add_argument('comparison', type=Path, nargs='?')
    parser.add_argument('--va', type=lambda s: int(s, 0), action='append')
    parser.add_argument('--size', type=lambda s: int(s, 0), default=128)
    args = parser.parse_args()
    if args.va:
        import capstone
        import pefile
        data = args.baseline.read_bytes()
        pe = pefile.PE(data=data)
        cs = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
        for va in args.va:
            offset = pe.get_offset_from_rva(va-pe.OPTIONAL_HEADER.ImageBase)
            for ins in cs.disasm(data[offset:offset+args.size], va):
                print(hex(ins.address), ins.bytes.hex(), ins.mnemonic, ins.op_str)
    elif args.comparison:
        inspect(args.baseline, args.comparison)
    else:
        parser.error('provide comparison or --va')
