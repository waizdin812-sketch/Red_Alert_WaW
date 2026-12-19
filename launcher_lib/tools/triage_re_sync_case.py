"""Read-only, bounded triage of one multi-client SYNC incident (not root cause)."""
from __future__ import annotations

import argparse
import hashlib
import json
import re
from pathlib import Path

STAR = re.compile(r"^\*{3,}\s*(.*?)\s*\*{3,}$")
BLOCK = re.compile(r"^-{5,}\s*(.*?)\s*-{5,}$")
LAYER = re.compile(r"^>{3,}\s*(.*?)\s*<{3,}$")
RING = re.compile(r"^CRC\[(\d+)\]=([0-9a-fA-F]+)$")
META = re.compile(r"^(Version|Short Version|Release Build|Frames|FrameSendRate|My Frame|Random Number):\s*(.*)$")
EVENT = re.compile(r"^(Type|Frame|ID|CRC|CommandCount|Delay):\s*(.*)$")


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def display(text):
    # Internal Latin-1 is a reversible byte mapping, not an encoding diagnosis.
    return text.encode('latin-1').decode('utf-8', errors='backslashreplace')


def parse_report(path):
    path = Path(path)
    raw = path.read_bytes()
    report = parse_report_bytes(raw, path.name, str(path.resolve()))
    report['mtime_ns'] = path.stat().st_mtime_ns
    return report


def parse_report_bytes(raw, filename, source):
    """Parse archive bytes without extracting or conflating file metadata."""
    metadata, event, ring, sections, blocks = {}, {}, {}, {}, {}
    warnings = []
    active = None
    in_event = False
    for number, line in enumerate(raw.splitlines(), 1):
        line = line.decode('latin-1').strip()
        match = META.match(line)
        if match:
            metadata[match[1].lower()] = match[2]
            active = None
        match = RING.match(line)
        if match:
            slot = int(match[1])
            if slot in ring or not 0 <= slot < 256:
                warnings.append(f'invalid or duplicate CRC slot at line {number}')
            ring[slot] = f'{int(match[2], 16):08x}'
        if line == 'Offending event:':
            in_event, active = True, None
            continue
        match = STAR.match(line)
        if match:
            name = match[1]
            if name in sections:
                warnings.append(f'duplicate category header {name}')
            active = sections.setdefault(name, [])
            in_event = False
            continue
        match = BLOCK.match(line) or LAYER.match(line)
        if match:
            name = match[1]
            if name in blocks:
                warnings.append(f'duplicate state block {name}')
            active = blocks.setdefault(name, [])
            in_event = False
            continue
        if in_event:
            match = EVENT.match(line)
            if match:
                event[match[1].lower()] = match[2].lower() if match[1] == 'CRC' else int(match[2])
        if active is not None and line:
            active.append((number, line))
    return dict(file=filename, path=source, sha256=digest(raw), bytes=len(raw),
                metadata=metadata, event=event,
                ring=ring, sections=sections, blocks=blocks, warnings=warnings)


def group_values(values):
    groups = {}
    for name, value in values.items():
        groups.setdefault(value, []).append(name)
    return [dict(value=value, reports=names) for value, names in groups.items()]


def compare_blocks(reports, field, limit=6):
    result = {}
    for name in sorted({key for r in reports for key in r[field]}):
        rows = {r['file']: r[field].get(name) for r in reports}
        hashes = {key: None if value is None else digest('\n'.join(x[1] for x in value).encode('latin-1'))
                  for key, value in rows.items()}
        examples, mismatch_count = [], 0
        for index in range(max((len(v or []) for v in rows.values()), default=0)):
            values = {key: value[index][1] if value is not None and index < len(value) else None
                      for key, value in rows.items()}
            if len(set(values.values())) > 1:
                mismatch_count += 1
                if len(examples) < limit:
                    examples.append(dict(ordinal=index, values={key: None if value is None else display(value)
                        for key, value in values.items()}, source_lines={key: value[index][0]
                        if value is not None and index < len(value) else None for key, value in rows.items()}))
        result[name] = dict(different=len(set(hashes.values())) > 1, groups=group_values(hashes),
                            row_counts={k: None if v is None else len(v) for k, v in rows.items()},
                            ordinal_mismatch_count=mismatch_count, examples=examples)
    return result


def compare_ring(reports):
    frames = [r['metadata'].get('frames') for r in reports]
    same_frame = len(reports) >= 2 and len(set(frames)) == 1 and frames[0] is not None
    frame = int(frames[0]) if same_frame else None
    slots = sorted(set.intersection(*(set(r['ring']) for r in reports)))
    slots = [slot for slot in slots if 0 <= slot < 256]
    differences = []
    for slot in slots:
        values = {r['file']: r['ring'][slot] for r in reports}
        if len(set(values.values())) > 1:
            differences.append(dict(slot=slot, candidate_frame=frame-((frame-slot)&255)
                                    if frame is not None else None, groups=group_values(values)))
    if frame is not None:
        differences.sort(key=lambda row: row['candidate_frame'])
    return dict(common_slots=len(slots), missing_slots={r['file']: sorted(set(range(256))-set(r['ring']))
                for r in reports}, same_report_frame=same_frame, differing_slots=len(differences),
                differences=differences,
                chronology_assumption='Candidate frames assume each slot holds its latest frame <= report frame. '
                    'Snapshot write timing/initialization is not established by plain SYNC; these are not proven timestamps.',
                earliest_retained_difference_is_root_cause=False)


def triage(paths, exe=None, legacy_index=None):
    if len(paths) < 2:
        raise ValueError('At least two reports from the same incident are required')
    reports = [parse_report(path) for path in paths]
    if len({r['file'] for r in reports}) != len(reports):
        raise ValueError('Duplicate report filenames: provide one incident with distinct report names')
    sections = compare_blocks(reports, 'sections')
    summaries = []
    for report in reports:
        summary = {k: v for k, v in report.items() if k not in ('sections', 'blocks', 'ring')}
        event = report['event']
        if event.get('type') == 28 and 'frame' in event and 'delay' in event:
            version = report['metadata'].get('version', '').lower()
            if '#359' in version:
                source = event['frame']-event['delay']
                slot = source & 255
                remote = event.get('crc', '').zfill(8)
                local = report['ring'].get(slot)
                summary['offending_crc_lookup'] = dict(status='audited-for-reported-version',
                    source_frame=source, slot=slot, local_crc=local, event_crc=remote,
                    equal=None if local is None else local == remote,
                    semantics='EXE359 audited type28 event_frame-delay; report does not identify earlier cause')
            else:
                summary['offending_crc_lookup'] = dict(status='version-semantics-unverified',
                    reported_version=report['metadata'].get('version'), event_frame=event['frame'],
                    delay=event['delay'],
                    semantics='Raw type28 fields only; EXE359 event_frame-delay mapping is not applied')
        summaries.append(summary)
    result = dict(schema='re-sync-triage-v1', reports=summaries, ring=compare_ring(reports),
        sections=sections, state_blocks=compare_blocks(reports, 'blocks'), root_cause_confirmed=False,
        status='snapshot-clues-only', limitations=[
            'User groups these files as one match; no match_id or per-client binary/configuration manifests supplied.',
            'Section and state examples use ordinal alignment, not stable cross-client object identity; insertions shift rows.',
            'Same CRC/hash cannot establish full state equality; different snapshot rows cannot identify the first writer.',
            'Offending event sender is not necessarily the faulty client; majority agreement is not correctness.',
            'Printed Random Number is not an initial seed and can be affected by the diagnostic path.',
            'Build label and file modification time do not establish incident time.',
            'Legacy category overlap is a search clue, not a shared root cause or proof of a fix.'])
    if exe:
        result['local_reference_exe'] = dict(path=str(Path(exe).resolve()), sha256=digest(Path(exe).read_bytes()),
            scope='Current local file only; not proof of binaries loaded by incident participants')
    if legacy_index:
        index = json.loads(Path(legacy_index).read_text(encoding='utf-8'))
        population = index['pattern_population']
        frequency = population['section_difference_frequency']
        result['legacy_context'] = dict(index_sha256=digest(Path(legacy_index).read_bytes()),
            total_events=index['events'], total_reports=index['reports'],
            eligible_events=population['same_frame_same_version_events'],
            category_overlap={name: frequency.get(re.sub(r'\s+CRCs?$', '', name, flags=re.I))
                for name, block in sections.items() if block['different']},
            limitation="Old index omits Bullet Type's header; null means unavailable/unlisted, not zero incidence.")
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory', type=Path)
    parser.add_argument('--exe', type=Path)
    parser.add_argument('--legacy-index', type=Path)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    paths = sorted(p for p in args.directory.iterdir() if p.is_file()
                   and re.fullmatch(r'SYNC.*\.TXT', p.name, re.I))
    result = triage(paths, args.exe, args.legacy_index)
    with args.output.open('x', encoding='utf-8') as output:
        json.dump(result, output, ensure_ascii=False, indent=2)
        output.write('\n')
    print(json.dumps(dict(output=str(args.output), reports=len(paths),
        differing_ring_slots=result['ring']['differing_slots'],
        differing_sections=[k for k,v in result['sections'].items() if v['different']],
        differing_state_blocks=[k for k,v in result['state_blocks'].items() if v['different']],
        event_lookups={r['file']: r.get('offending_crc_lookup') for r in result['reports']}), ensure_ascii=False))


if __name__ == '__main__':
    main()
