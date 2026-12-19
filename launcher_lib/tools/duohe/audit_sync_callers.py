"""Find direct calls to the checksum routine in the current executable."""
import json
import struct
import capstone
import pefile
from audit_baseline import HERE, ROOT, sha


def main():
    raw = (ROOT / 'gamemd.exe').read_bytes()
    pe = pefile.PE(data=raw)
    base = pe.OPTIONAL_HEADER.ImageBase
    cs = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
    references = []
    for section in pe.sections:
        if not section.Characteristics & 0x20000000:
            continue
        data = section.get_data()
        offset = data.find(b'\xe8')
        while offset >= 0 and offset + 5 <= len(data):
            address = base + section.VirtualAddress + offset
            destination = address + 5 + struct.unpack_from('<i', data, offset + 1)[0]
            if destination == 0x64DAB0:
                references.append({'address': hex(address),
                    'surrounding_disassembly_unaligned': [
                        f'{i.address:08X}: {i.mnemonic} {i.op_str}'
                        for i in cs.disasm(pe.get_data(address - base - 48, 128), address - 48)]})
            offset = data.find(b'\xe8', offset + 1)
    report = {'exe_sha256': sha(raw), 'target': '0x64dab0', 'references': references,
              'limits': 'Direct-call byte-pattern search; surrounding decode may start mid-instruction. Does not measure runtime frequency or include indirect calls.'}
    (HERE / 'sync_callers.json').write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()
