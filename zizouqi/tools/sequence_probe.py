"""Verify animation delay constants against this project's actual executable."""
import hashlib
import json
from pathlib import Path

from capstone import Cs, CS_ARCH_X86, CS_MODE_32
import pefile

from zizouqi.assets import ROOT
from zizouqi.sequence import ACTION_DELAYS, ACTION_NAMES


def main():
    raw = (ROOT / 'gamemd.exe').read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    expected = '0dfbfdcb8404f5c43f8689c600f6231adf133399b7d7601d37dda26405a5edba'
    if digest != expected:
        raise ValueError('Unverified executable build: '+digest)
    pe = pefile.PE(data=raw)
    base = pe.OPTIONAL_HEADER.ImageBase
    table = pe.get_data(0x7EAF7C-base, 42*4)
    records = {name: list(table[i*4:i*4+4]) for i, name in enumerate(ACTION_NAMES)}
    assert all(record[3] == ACTION_DELAYS[name] for name, record in records.items())
    decoder = Cs(CS_ARCH_X86, CS_MODE_32)
    instructions = [dict(address=hex(i.address), bytes=i.bytes.hex(),
                         instruction=i.mnemonic+' '+i.op_str)
                    for i in decoder.disasm(pe.get_data(0x51DA1F-base, 0x2B), 0x51DA1F)]
    evidence = dict(sha256=digest, table_address='0x7EAF7C', records=records,
                    instructions=instructions,
                    scope='Static table and StageClass timer initialization only; '
                          'wall-clock game speed and action transitions remain unverified.')
    destination = ROOT / 'zizouqi/evidence/engine/sequence-probe.json'
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(json.dumps(evidence, indent=2)+'\n', encoding='utf-8')
    print('42 current-EXE action delays verified')


if __name__ == '__main__':
    main()
