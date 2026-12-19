"""Re-read current PE against this pass's saved evidence; never assert gameplay completeness."""
import argparse
import hashlib
import json
import re
from pathlib import Path

import pefile

from export_infantry_pe_evidence import EXPECTED_SHA256


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True,
                        help='New audit output; the historical audit is never overwritten.')
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Refusing to overwrite evidence')
    raw = Path('gamemd.exe').read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    if digest != EXPECTED_SHA256:
        raise ValueError('Executable changed')
    pe = pefile.PE(data=raw, fast_load=True)
    base = pe.OPTIONAL_HEADER.ImageBase
    failures, files, checked = [], [], set()

    def check(va, hex_bytes, origin):
        address = int(va, 16) if isinstance(va, str) else va
        expected = bytes.fromhex(hex_bytes)
        section = next((s for s in pe.sections
                        if 0 <= address - base - s.VirtualAddress
                        and address - base - s.VirtualAddress + len(expected) <= s.SizeOfRawData), None)
        if section is None:
            failures.append(f'{origin}: not file-backed {address:#x}')
            return
        offset = section.PointerToRawData + address - base - section.VirtualAddress
        if raw[offset:offset + len(expected)] != expected:
            failures.append(f'{origin}: bytes differ at {address:#x}')
        checked.update(range(address, address + len(expected)))

    # This auditor belongs to the first pass. Later exploratory / partial CFG
    # artifacts have their own component manifests and must not be globbed in.
    baseline_names = [
        'ammo_emulation', 'ammo_gates_cfg', 'ammo_ghidra_bytecheck',
        'ammo_movement_emulation', 'ammo_patch_probe', 'canfire_cfg',
        'canfire_rea', 'capacity_movement_gate', 'deployer_loader', 'fire_cfg',
        'movement_cfg', 'movement_dispatch', 'posture_loader', 'reload_loader_probe',
    ]
    for name in baseline_names:
        path = Path(f'doc/gamemd_infantry_{name}_20261029.json')
        data = path.read_bytes()
        record = json.loads(data.decode('utf-8-sig'))
        files.append({'path':str(path), 'sha256':hashlib.sha256(data).hexdigest()})
        if record.get('schema') == 'infantry-pe-evidence-v1':
            if record['binary_sha256'] != digest:
                failures.append(f'{path}: wrong sample')
            for window in record['windows']:
                check(window['va'], window['bytes'], path)
            for slot in record['slots']:
                check(slot['pointer_va'], slot['bytes'], path)
                if int.from_bytes(bytes.fromhex(slot['bytes']), 'little') != int(slot['target'], 16):
                    failures.append(f'{path}: pointer target differs')
            for string in record.get('strings', []):
                check(string['va'], string['bytes'], path)
                if bytes.fromhex(string['bytes']).rstrip(b'\0').decode('ascii') != string['ascii']:
                    failures.append(f'{path}: string value differs')
            for walk in record.get('walks', []):
                starts, occupied = set(), {}
                if walk['instruction_count'] != len(walk['instructions']):
                    failures.append(f'{path}: incorrect instruction count')
                for instruction in walk['instructions']:
                    if 'bytes' not in instruction:
                        failures.append(f'{path}: unresolved instruction')
                        continue
                    check(instruction['va'], instruction['bytes'], path)
                    start = int(instruction['va'], 16)
                    if start in starts:
                        failures.append(f'{path}: duplicate address {start:#x}')
                    starts.add(start)
                    for byte_address in range(start, start + len(bytes.fromhex(instruction['bytes']))):
                        if byte_address in occupied and occupied[byte_address] != start:
                            failures.append(f'{path}: overlapping instruction at {byte_address:#x}')
                        occupied[byte_address] = start
                for instruction in walk['instructions']:
                    if any(int(s, 16) not in starts for s in instruction.get('successors', [])):
                        failures.append(f'{path}: successor missing from saved traversal')
                if walk['issues'] or walk['limit_hit']:
                    failures.append(f'{path}: traversal reports unresolved coverage')
            verification = record.get('ghidra_verification')
            if verification:
                source = Path(verification['path']).read_bytes()
                if hashlib.sha256(source).hexdigest() != verification['sha256']:
                    failures.append(f'{path}: Ghidra export changed')
                instructions = list(re.finditer(r'^INSN ([0-9a-fA-F]+) ([0-9a-fA-F]+) (.+)$',
                                                source.decode('utf-8'), re.M))
                declared = re.search(r'^EXPORT_COMPLETE functions=(\d+) instructions=(\d+)\s*$',
                                     source.decode('utf-8'), re.M)
                if declared is None or int(declared[2]) != len(instructions) or len(instructions) != verification['records']:
                    failures.append(f'{path}: Ghidra coverage count mismatch')
                for instruction in instructions:
                    check(instruction[1], instruction[2], verification['path'])
        elif record.get('schema') == 'infantry-isolated-cpu-emulation-v1':
            if record['binary_sha256'] != digest or record['passed'] != len(record['cases']):
                failures.append(f'{path}: emulation identity/count differs')
            for case in record['cases']:
                if not case['passed'] or any(case['actual'][key] != value for key, value in case['expected'].items()):
                    failures.append(f'{path}: emulation expected result differs')
        elif path.name == 'gamemd_infantry_canfire_rea_20261029.json':
            if record.get('ok') is not False:
                failures.append('REA diagnostic unexpectedly is not a failed lookup')
            details = record['error']['details']['diagnostics']
            if details['target_sha256'] != digest:
                failures.append('REA diagnostic sample differs')

    cfg = json.loads(Path('doc/gamemd_infantry_fire_cfg_20261029.json').read_text())
    fire = {i['va']:i for i in cfg['walks'][0]['instructions']}
    for address, expected in {'0x6fdfa8':'e9fde25200', '0xc2bb54':'e95424adff',
                              '0x6ff65a':'ff9090030000'}.items():
        if fire.get(address, {}).get('bytes') != expected:
            failures.append(f'Critical firing edge differs: {address}')
    matrix = json.loads(Path('doc/gamemd_infantry_feature_matrix.json').read_text(encoding='utf-8'))
    if matrix.get('goal_status') != 'active' or matrix.get('game_runtime_validated') is not False:
        failures.append('Matrix overstates completion')
    if len(matrix['features']) != 7:
        failures.append('Named feature scope lost')
    for path in [Path('tools/TraceInfantryEvidence.java'), Path('tools/export_infantry_pe_evidence.py'),
                 Path('tools/validate_infantry_ammo_emulation.py'), Path('tools/export_infantry_feature_matrix.py'),
                 Path('doc/gamemd_infantry_findings_20261029.md')]:
        data = path.read_bytes()
        files.append({'path':str(path), 'sha256':hashlib.sha256(data).hexdigest()})
    result = {'schema':'infantry-pass-audit-v1', 'binary_sha256':digest,
              'unique_file_backed_byte_addresses_checked':len(checked), 'failures':failures,
              'artifacts':files, 'goal_status':'active', 'game_runtime_validation':False,
              'limitation':'Verifies saved-byte identity, traversal structure and recorded case consistency; not control-flow feasibility or gameplay.'}
    target = args.output
    with target.open('x', encoding='utf-8') as stream:
        stream.write(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({'output':str(target),'unique_bytes':len(checked),'failures':failures}))
    if failures:
        raise SystemExit(1)


if __name__ == '__main__':
    main()
