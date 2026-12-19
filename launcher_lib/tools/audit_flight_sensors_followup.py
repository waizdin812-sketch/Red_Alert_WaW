"""Audit this bounded sensor pass without claiming whole-game coverage."""
import hashlib
import json
import re
from pathlib import Path
import pefile
from export_infantry_pe_evidence import EXPECTED_SHA256

raw = Path('gamemd.exe').read_bytes()
digest = hashlib.sha256(raw).hexdigest()
assert digest == EXPECTED_SHA256
pe = pefile.PE(data=raw, fast_load=True)
base = pe.OPTIONAL_HEADER.ImageBase
errors, limitations, artifacts, touched = [], [], [], set()
def check(va, encoded):
    va = int(va, 16) if isinstance(va, str) else va
    expected = bytes.fromhex(encoded)
    offset = pe.get_offset_from_rva(va - base)
    if raw[offset:offset + len(expected)] != expected:
        errors.append(f'Byte mismatch at {va:#x}')
    touched.update(range(va, va + len(expected)))

for path in sorted(Path('doc').glob('gamemd_flight_sensors_followup*20261029.json')):
    if '_audit_' in path.name:
        continue
    data = path.read_bytes()
    record = json.loads(data)
    artifacts.append({'path': str(path), 'sha256': hashlib.sha256(data).hexdigest()})
    assert record['binary_sha256'] == digest
    if record.get('schema') == 'infantry-pe-evidence-v1':
        for window in record['windows']:
            check(window['va'], window['bytes'])
        for string in record.get('strings', []):
            check(string['va'], string['bytes'])
        for slot in record['slots']:
            check(slot['pointer_va'], slot['bytes'])
            assert int.from_bytes(bytes.fromhex(slot['bytes']), 'little') == int(slot['target'], 16)
        for walk in record['walks']:
            assert len(walk['instructions']) == walk['instruction_count']
            assert not walk['limit_hit']
            assert not walk['overlapping_instruction_bytes']
            starts = {row['va'] for row in walk['instructions']}
            for row in walk['instructions']:
                check(row['va'], row['bytes'])
                assert all(successor in starts for successor in row['successors'])
            if walk['issues']:
                assert walk['entry'] == '0x54aec0' and walk['issues'] == [{'va': '0x54b03c', 'reason': 'indirect jump not resolved'}]
                limitations.append({'path': str(path), 'entry': walk['entry'], 'issues': walk['issues'],
                                    'resolution': 'Seven exact switch-table pointer values preserved separately; base walker does not follow table branches.'})
        verification = record.get('ghidra_verification')
        if verification:
            source = Path(verification['path']).read_bytes()
            assert hashlib.sha256(source).hexdigest() == verification['sha256']
            lines = list(re.finditer(r'^INSN ([0-9a-fA-F]+) ([0-9a-fA-F]+) (.+)$', source.decode(), re.M))
            marker = re.search(r'^EXPORT_COMPLETE functions=(\d+) instructions=(\d+)', source.decode(), re.M)
            assert marker and int(marker[2]) == len(lines) == verification['records']
            for row in lines:
                check(row[1], row[2])
    elif record.get('schema') == 'flight-sensors-emulation-v1':
        assert record['all_passed'] and record['test_count'] == len(record['results'])
        assert all(row['passed'] and row['actual'] == row['expected'] for row in record['results'])
    else:
        errors.append('Unknown schema: ' + str(path))
for path in [Path('tools/validate_flight_sensors_followup.py'), Path('tools/audit_flight_sensors_followup.py'),
             Path('doc/gamemd_flight_sensors_followup_20261029.md'), Path('doc/gamemd_flight_sensors_followup_ghidra_20261029.txt')]:
    data = path.read_bytes()
    assert '\ufffd' not in data.decode('utf-8')
    artifacts.append({'path': str(path), 'sha256': hashlib.sha256(data).hexdigest()})
result = {'schema': 'flight-sensors-pass-audit-v1', 'binary_sha256': digest, 'failures': errors,
          'unique_file_backed_byte_addresses_checked': len(touched), 'known_coverage_limits': limitations,
          'artifact_sha256': artifacts, 'game_runtime_validated': False, 'exe_modified': False,
          'note': 'Byte identity and saved test consistency only. Unaligned probe windows are retained and excluded from semantic claims in the report.'}
target = Path('doc/gamemd_flight_sensors_followup_audit_20261029.json')
target.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
print(json.dumps({'output': str(target), 'unique_bytes': len(touched), 'failures': errors, 'known_cfg_gaps': len(limitations)}))
if errors:
    raise SystemExit(1)
