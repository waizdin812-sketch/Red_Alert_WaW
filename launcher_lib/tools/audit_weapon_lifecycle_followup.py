"""Audit retained weapon-lifecycle evidence against the hash-pinned PE."""
import argparse
import hashlib
import json
import re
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
    decoder = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
    covered, files, unresolved, walks, anchors = set(), [], [], {}, []

    def read(va, size):
        section = next(s for s in pe.sections if 0 <= va-base-s.VirtualAddress
                       and va-base-s.VirtualAddress+size <= s.SizeOfRawData)
        offset = section.PointerToRawData+va-base-section.VirtualAddress
        return raw[offset:offset+size]

    def check(va, code):
        va = int(va, 0) if isinstance(va, str) else va
        data = bytes.fromhex(code)
        assert read(va, len(data)) == data, hex(va)
        covered.update(range(va, va+len(data)))

    for name in ('dispatch', 'deploy_transport', 'command_crate_cfg', 'branches', 'input_event', 'ghidra_bytecheck'):
        path = Path(f'doc/gamemd_weapon_lifecycle_followup_{name}_20261029.json')
        blob = path.read_bytes()
        data = json.loads(blob)
        assert data['binary_sha256'] == digest
        selected = {'walks': [], 'windows_as_raw_bytes_only': [], 'slots': [], 'strings': []}
        for slot in data['slots']:
            check(slot['pointer_va'], slot['bytes'])
            assert struct.unpack('<I', bytes.fromhex(slot['bytes']))[0] == int(slot['target'], 0)
            selected['slots'].append(slot['pointer_va'])
        for window in data['windows']:
            check(window['va'], window['bytes'])
            selected['windows_as_raw_bytes_only'].append(window['va'])
        for string in data['strings']:
            check(string['va'], string['bytes'])
            assert bytes.fromhex(string['bytes'])[:-1].decode('ascii') == string['ascii']
            selected['strings'].append(string['va'])
        for walk in data['walks']:
            assert not walk['limit_hit'] and not walk['overlapping_instruction_bytes']
            assert walk['instruction_count'] == len(walk['instructions'])
            starts = {r['va'] for r in walk['instructions']}
            assert len(starts) == walk['instruction_count']
            occupied = set()
            for row in walk['instructions']:
                check(row['va'], row['bytes'])
                va, code = int(row['va'], 0), bytes.fromhex(row['bytes'])
                instruction = next(decoder.disasm(code, va, count=1))
                assert instruction.size == len(code)
                assert (instruction.mnemonic, instruction.op_str) == (row['mnemonic'], row['operands'])
                assert set(row['successors']).issubset(starts)
                region = set(range(va, va+len(code)))
                assert not occupied.intersection(region)
                occupied.update(region)
            if walk['issues']:
                unresolved.append({'file': str(path), 'entry': walk['entry'], 'issues': walk['issues']})
            selected['walks'].append(walk['entry'])
            walks[walk['entry']] = walk['instruction_count']
        verification = data.get('ghidra_verification')
        if verification:
            source = Path(verification['path']).read_bytes()
            assert hashlib.sha256(source).hexdigest() == verification['sha256']
            text = source.decode('utf-8')
            records = list(re.finditer(r'^INSN ([0-9a-fA-F]+) ([0-9a-fA-F]+) (.+)$', text, re.M))
            declared = re.search(r'^EXPORT_COMPLETE functions=(\d+) instructions=(\d+)\s*$', text, re.M)
            assert declared and int(declared[1]) == 6 and int(declared[2]) == len(records) == 2211
            assert verification['records'] == len(records) and verification['mismatches'] == 0
            for row in records:
                check(int(row[1], 16), row[2])
            selected['ghidra_records'] = len(records)
        files.append({'path': str(path), 'sha256': hashlib.sha256(blob).hexdigest(), 'selected': selected})

    for va, target, label in ((0x4C8134, 0x4C76BC, 'event 9 switch branch'),
                              (0x4833F0, 0x483125, 'crate effect 11 firepower branch'),
                              (0x4833C8, 0x482041, 'crate effect 1 unit branch')):
        value = struct.unpack('<I', read(va, 4))[0]
        assert value == target
        anchors.append({'va': hex(va), 'bytes': read(va, 4).hex(), 'target': hex(value), 'label': label})
    pointer_va = 0x82091C + 9*4
    pointer = struct.unpack('<I', read(pointer_va, 4))[0]
    name = read(pointer, 64).split(b'\0', 1)[0].decode('ascii')
    anchors.append({'va': hex(pointer_va), 'bytes': read(pointer_va, 4).hex(),
                    'target': hex(pointer), 'ascii': name, 'string_bytes': (name.encode('ascii')+b'\0').hex()})
    provenance_paths = [Path(__file__), Path('tools/export_infantry_pe_evidence.py'),
                        Path('doc/gamemd_weapon_lifecycle_followup_20261103.md')]
    provenance = [{'path': str(p), 'sha256': hashlib.sha256(p.read_bytes()).hexdigest()} for p in provenance_paths]
    result = {'schema': 'weapon-lifecycle-followup-audit-v1', 'binary_sha256': digest,
              'unique_byte_addresses': len(covered), 'failures': [], 'files': files, 'walks': walks,
              'direct_pe_anchors': anchors, 'unresolved_flow_boundaries': unresolved, 'provenance': provenance,
              'limitations': ['No gameplay execution or synthetic CPU emulation in this audit.',
                              'CFG follows direct jumps, not recursive call or dynamic dispatch closure.',
                              '0x54C9C8 is an unaligned exploratory window: bytes verified, decoded semantics excluded.',
                              'Data windows and pointer tables are not instruction evidence.',
                              'No global absence claim for weapon selection or pickup; unresolved switches remain.',
                              'Current PE contains extension sections; clean-original attribution is not established.']}
    with args.output.open('x', encoding='utf-8') as output:
        json.dump(result, output, ensure_ascii=False, indent=2)
        output.write('\n')
    print(json.dumps({'output': str(args.output), 'unique_bytes': len(covered),
                      'walks': len(walks), 'ghidra_records': 2211,
                      'unresolved_walks': len(unresolved), 'event_9_name': name, 'failures': []}))


if __name__ == '__main__':
    main()
