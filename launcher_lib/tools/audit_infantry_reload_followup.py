"""Recheck explicit final reload components; retain unresolved flow boundaries."""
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
    decoder.detail = True
    covered, files, unresolved, failures, all_walks = set(), [], [], [], {}
    specs = {
        'dispatch': {'slots': True},
        'inherited': {'walks': {'0x51b350'}, 'ghidra': True},
        'initialization': {'walks': {'0x4da530', '0x521960'}, 'slots': True, 'windows': True, 'strings': True},
        'save': {'walks': True, 'slots': True, 'windows': True},
        'update_verified': {'walks': True, 'slots': True},
        'stream': {'walks': True},
        'rawstream': {'walks': True},
        'persistence': {'walks': True, 'windows': True},
        'rules': {'windows': True, 'strings': True},
    }

    def check(va, hex_bytes, context):
        address = int(va, 0) if isinstance(va, str) else va
        data = bytes.fromhex(hex_bytes)
        section = next((s for s in pe.sections if 0 <= address-base-s.VirtualAddress
                        and address-base-s.VirtualAddress+len(data) <= s.SizeOfRawData), None)
        assert section is not None, (context, hex(address))
        offset = section.PointerToRawData+address-base-section.VirtualAddress
        if raw[offset:offset+len(data)] != data:
            failures.append(f'{context}: bytes differ at {address:#x}')
        covered.update(range(address, address+len(data)))

    for name, selection in specs.items():
        path = Path(f'doc/gamemd_infantry_reload_{name}_followup_20261029.json')
        blob = path.read_bytes()
        data = json.loads(blob)
        assert data['binary_sha256'] == digest
        selected = {'walks': [], 'windows': [], 'slots': [], 'strings': []}
        if selection.get('slots'):
            for slot in data['slots']:
                check(slot['pointer_va'], slot['bytes'], str(path))
                assert struct.unpack('<I', bytes.fromhex(slot['bytes']))[0] == int(slot['target'], 0)
                selected['slots'].append(slot['pointer_va'])
        if selection.get('windows'):
            for window in data['windows']:
                check(window['va'], window['bytes'], str(path))
                selected['windows'].append(window['va'])
        if selection.get('strings'):
            for string in data['strings']:
                check(string['va'], string['bytes'], str(path))
                assert bytes.fromhex(string['bytes'])[:-1].decode('ascii') == string['ascii']
                selected['strings'].append(string['va'])
        for walk in data['walks']:
            accepted = selection.get('walks', set())
            if accepted is not True and walk['entry'] not in accepted:
                continue
            assert not walk['limit_hit'] and not walk['overlapping_instruction_bytes']
            assert walk['instruction_count'] == len(walk['instructions'])
            occupied, starts = {}, {i['va'] for i in walk['instructions']}
            assert len(starts) == walk['instruction_count']
            for row in walk['instructions']:
                check(row['va'], row['bytes'], str(path))
                address, code = int(row['va'], 0), bytes.fromhex(row['bytes'])
                instruction = next(decoder.disasm(code, address, count=1))
                assert instruction.size == len(code)
                assert (instruction.mnemonic, instruction.op_str) == (row['mnemonic'], row['operands'])
                assert set(row['successors']).issubset(starts)
                for byte in range(address, address+len(code)):
                    assert byte not in occupied
                    occupied[byte] = address
            if walk['issues']:
                unresolved.append({'path': str(path), 'entry': walk['entry'], 'issues': walk['issues']})
            selected['walks'].append(walk['entry'])
            all_walks[walk['entry']] = walk
        if selection.get('ghidra'):
            verification = data['ghidra_verification']
            source = Path(verification['path']).read_bytes()
            assert hashlib.sha256(source).hexdigest() == verification['sha256']
            text = source.decode('utf-8')
            records = list(re.finditer(r'^INSN ([0-9a-fA-F]+) ([0-9a-fA-F]+) (.+)$', text, re.M))
            declared = re.search(r'^EXPORT_COMPLETE functions=(\d+) instructions=(\d+)\s*$', text, re.M)
            assert declared and int(declared[2]) == len(records) == verification['records'] == 3434
            assert len(re.findall(r'^INSN ', text, re.M)) == len(records)
            for row in records:
                check(int(row[1], 16), row[2], verification['path'])
            selected['ghidra_instruction_records'] = len(records)
        files.append({'path': str(path), 'sha256': hashlib.sha256(blob).hexdigest(), 'selected': selected})

    negative = []
    for entry in ('0x51bab0', '0x4da530', '0x6f9e50', '0x51b350'):
        walk = all_walks[entry]
        matches = []
        for row in walk['instructions']:
            instruction = next(decoder.disasm(bytes.fromhex(row['bytes']), int(row['va'], 0), count=1))
            if instruction.id != capstone.x86.X86_INS_CALL:
                continue
            if any((op.type == capstone.x86.X86_OP_IMM and op.imm in (0x6fb010, 0x6fb080))
                   or (op.type == capstone.x86.X86_OP_MEM and op.mem.disp == 0x424)
                   for op in instruction.operands):
                matches.append(row['va'])
        assert not matches
        negative.append({'entry': entry, 'instructions': walk['instruction_count'], 'direct_reload_calls': len(matches)})
    path = Path('doc/gamemd_infantry_reload_followup_emulation_20261029.json')
    blob = path.read_bytes()
    data = json.loads(blob)
    assert data['binary_sha256'] == digest and data['passed'] == data['total'] == len(data['cases']) == 10
    for row in data['cases']:
        assert row['passed'] and all(row['actual'][k] == v for k, v in row['expected'].items())
    files.append({'path': str(path), 'sha256': hashlib.sha256(blob).hexdigest(), 'cases': 10})
    provenance = []
    for source_path in (Path(__file__), Path('tools/export_infantry_pe_evidence.py'),
                        Path('tools/validate_infantry_reload_followup.py'),
                        Path('doc/gamemd_infantry_reload_followup_20261029.md')):
        provenance.append({'path': source_path.as_posix(),
                           'sha256': hashlib.sha256(source_path.read_bytes()).hexdigest()})
    result = {'schema': 'infantry-reload-followup-audit-v2', 'binary_sha256': digest,
              'provenance': provenance,
              'unique_byte_addresses': len(covered), 'failures': failures, 'files': files,
              'bounded_negative_search': negative, 'unresolved_flow_boundaries': unresolved,
              'excluded': ['reload_update_followup: entire exploratory file, especially unaligned 0x701B10 walk',
                           'reload_dispatch_followup: 0x51BA00 exploratory window',
                           'reload_rawstream_followup: 0x6F2BEF exploratory window',
                           'reload_initialization_followup: 0x517BA0 mid-function exploratory walk',
                           'reload_update_verified_followup: 0x701B09 partial-tail exploratory window'],
              'limitations': ['Negative search covers direct function bodies, not recursive/dynamic callee closure.',
                              '0x701900 has an unresolved indirect branch at 0x702049.',
                              'Synthetic stream roundtrip is not full saved-game or network validation.']}
    with args.output.open('x', encoding='utf-8') as output:
        json.dump(result, output, ensure_ascii=False, indent=2)
        output.write('\n')
    print(json.dumps({'output': str(args.output), 'unique_bytes': len(covered),
                      'files': len(files), 'unresolved_flow_boundaries': unresolved, 'failures': failures}))
    if failures:
        raise SystemExit(1)


if __name__ == '__main__':
    main()
