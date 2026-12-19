"""Recheck final movement-followup evidence against the unchanged PE."""
import argparse
import hashlib
import json
import struct
from pathlib import Path

import capstone
import pefile

from export_infantry_pe_evidence import EXPECTED_SHA256


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Refusing to overwrite evidence')
    raw = Path('gamemd.exe').read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    assert digest == EXPECTED_SHA256
    pe = pefile.PE(data=raw, fast_load=True)
    base = pe.OPTIONAL_HEADER.ImageBase
    md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
    names = ['base', 'slots', 'loco', 'process', 'dispatch', 'animation',
             'verified_dispatch', 'occupation', 'side_effects']
    files, failures, byte_addresses = [], [], set()

    def check(va, data, context):
        address = int(va, 0) if isinstance(va, str) else va
        expected = bytes.fromhex(data)
        actual = pe.get_data(address - base, len(expected))
        if actual != expected:
            failures.append(context + ': bytes differ')
        byte_addresses.update(range(address, address + len(expected)))

    for name in names:
        path = Path(f'doc/gamemd_infantry_movement_followup_{name}_20261029.json')
        blob = path.read_bytes()
        evidence = json.loads(blob)
        assert evidence['binary_sha256'] == digest
        issue_rows = []
        for window in evidence['windows']:
            check(window['va'], window['bytes'], str(path))
        for slot in evidence['slots']:
            check(slot['pointer_va'], slot['bytes'], str(path))
            assert struct.unpack('<I', bytes.fromhex(slot['bytes']))[0] == int(slot['target'], 0)
        for string in evidence['strings']:
            check(string['va'], string['bytes'], str(path))
        for walk in evidence['walks']:
            assert not walk['limit_hit'] and not walk['overlapping_instruction_bytes']
            assert walk['instruction_count'] == len(walk['instructions'])
            addresses = {row['va'] for row in walk['instructions']}
            for row in walk['instructions']:
                check(row['va'], row['bytes'], str(path) + ':' + row['va'])
                instruction = next(md.disasm(bytes.fromhex(row['bytes']), int(row['va'], 0), count=1))
                assert instruction.mnemonic == row['mnemonic'] and instruction.op_str == row['operands']
                assert set(row['successors']).issubset(addresses)
            issue_rows.extend(walk['issues'])
        files.append({'path': str(path), 'sha256': hashlib.sha256(blob).hexdigest(),
                      'walk_count': len(evidence['walks']), 'issues': issue_rows})
    path = Path('doc/gamemd_infantry_movement_followup_emulation_final_20261029.json')
    blob = path.read_bytes()
    emulation = json.loads(blob)
    assert emulation['binary_sha256'] == digest
    assert emulation['passed'] == len(emulation['cases']) == 17
    assert emulation['failed'] == 0 and all(case['passed'] for case in emulation['cases'])
    for table in emulation['tables']:
        check(table['va'], table['bytes'], str(path))
    files.append({'path': str(path), 'sha256': hashlib.sha256(blob).hexdigest(), 'cases': 17})
    threshold = pe.get_data(0x7E3860 - base, 8)
    check(0x7E3860, threshold.hex(), 'speed threshold')
    result = {'schema': 'infantry-movement-followup-audit-v1', 'binary_sha256': digest,
              'files': files, 'unique_byte_addresses': len(byte_addresses), 'failures': failures,
              'speed_threshold': {'va': '0x7e3860', 'bytes': threshold.hex(),
                                  'double': struct.unpack('<d', threshold)[0]},
              'excluded_exploratory_files': ['candidates', 'command', 'sequence',
                                            'emulation', 'emulation_verified'],
              'limitations': ['Earlier exploratory windows include unaligned starts; they are not final evidence.',
                              '0x520B27 indirect switch remains an explicit CFG issue; tables and real CPU emulation supplement it.',
                              'Byte verification and synthetic emulation do not prove complete engine execution.']}
    with args.output.open('x', encoding='utf-8') as stream:
        json.dump(result, stream, indent=2, ensure_ascii=False)
        stream.write('\n')
    print(json.dumps({'output': str(args.output), 'files': len(files),
                      'unique_byte_addresses': len(byte_addresses), 'failures': failures}))
    if failures:
        raise SystemExit(1)


if __name__ == '__main__':
    main()
