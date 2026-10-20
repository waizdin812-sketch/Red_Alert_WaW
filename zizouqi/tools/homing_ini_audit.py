"""Locate original homing INI key references; static evidence, not execution."""
import hashlib
import json
import struct

import pefile
from capstone import Cs, CS_ARCH_X86, CS_MODE_32

from zizouqi.assets import ROOT


def main():
    raw = (ROOT/'gamemd.exe').read_bytes()
    pe = pefile.PE(data=raw)
    base = pe.OPTIONAL_HEADER.ImageBase
    mapped = pe.get_memory_mapped_image()
    decoder = Cs(CS_ARCH_X86, CS_MODE_32)
    records = []
    for key in ('Acceleration', 'CourseLockDuration', 'MissileROTVar',
                'MissileSafetyAltitude', 'VeryHigh', 'Level'):
        boundary = mapped.find(b'\0'+key.encode()+b'\0')
        assert boundary >= 0, key
        offset = boundary+1
        address = base+offset
        needle = b'\x68'+struct.pack('<I', address)
        start = 0
        refs = []
        while True:
            index = mapped.find(needle, start)
            if index < 0:
                break
            instructions = [dict(address=hex(i.address), bytes=i.bytes.hex(),
                instruction=i.mnemonic+' '+i.op_str)
                for i in decoder.disasm(mapped[index:index+80], base+index)]
            refs.append(dict(address=hex(base+index), instructions=instructions))
            start = index+5
        records.append(dict(key=key, string_address=hex(address), push_references=refs))
        print(key, hex(address), [r['address'] for r in refs])
        for ref in refs:
            print('\n'.join(i['address']+' '+i['instruction'] for i in ref['instructions'][:12]))
    (ROOT/'zizouqi/evidence/engine/homing-ini-audit.json').write_text(json.dumps(dict(
        sha256=hashlib.sha256(raw).hexdigest(), scope='Static literal push references only; '
        'not proof of execution or full INI default behavior', records=records), indent=2)+'\n', encoding='utf-8')


if __name__ == '__main__':
    main()
