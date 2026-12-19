"""Compare candidate overwrite spans with this NP2's declared Syringe hooks."""
import argparse
import hashlib
import json
import struct
from pathlib import Path

import pefile
from audit_re_spawner_diagnostic_hooks import EXPECTED_SHA256


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('candidate', type=Path)
    args = parser.parse_args()
    raw = args.candidate.read_bytes()
    meta = json.loads(args.candidate.with_suffix('.exe.json').read_text(encoding='utf-8'))
    assert hashlib.sha256(raw).hexdigest() == meta['candidate_sha256']
    dll = Path('CnCNet-Spawner-NP2.dll').read_bytes()
    digest = hashlib.sha256(dll).hexdigest()
    assert digest == EXPECTED_SHA256
    pe = pefile.PE(data=dll)
    table = next(s for s in pe.sections if s.Name.rstrip(b'\0') == b'.syhks00')
    hooks = []
    for offset in range(table.PointerToRawData, table.PointerToRawData + table.SizeOfRawData, 16):
        address, size, name = struct.unpack_from('<III', dll, offset)
        if name:
            hooks.append(dict(address=address, size=size,
                name=pe.get_string_at_rva(name - pe.OPTIONAL_HEADER.ImageBase).decode('ascii')))
    sites = list(meta['hooks'])
    if meta.get('sync_dump'): sites.append(dict(meta['sync_dump'], name='SYNC-entry'))
    checks = []
    for site in sites:
        start, size = int(site['site'], 16), len(bytes.fromhex(site['patch']))
        overlap = [h for h in hooks if h['address'] < start + size and h['address'] + h['size'] > start]
        checks.append(dict(site=hex(start), size=size, name=site['name'], overlaps=overlap))
    result = dict(candidate_sha256=meta['candidate_sha256'], np2_sha256=digest,
        declared_hooks=len(hooks), checks=checks,
        declared_overlap_count=sum(len(c['overlaps']) for c in checks),
        limitations=['Only declared .syhks00 overwrite spans; dynamic startup writes not enumerated.',
                     'No loaded-memory comparison or control-flow/thread-safety compatibility proof.',
                     'Zero static overlaps does not establish multiplayer safety or NP2 innocence.'])
    output = Path('log/re_factory_ring_np2_overlap_20261113.json')
    output.write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
