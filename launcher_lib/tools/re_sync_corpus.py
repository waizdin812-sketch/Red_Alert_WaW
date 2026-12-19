"""Inventory independent SYNC incidents; snapshot similarity is not causation."""
from __future__ import annotations

import argparse
from collections import Counter
import hashlib
import io
import json
from pathlib import Path
import re
import zipfile

from tools.triage_re_sync_case import compare_blocks, compare_ring, parse_report, parse_report_bytes


def summarize_incident(name, reports, cohort):
    reasons = []
    frames = [r['metadata'].get('frames') for r in reports]
    versions = [r['metadata'].get('version') for r in reports]
    if len(reports) < 2:
        reasons.append('fewer-than-two-reports')
    if any(f is None or not f.isdecimal() for f in frames):
        reasons.append('missing-or-invalid-report-frame')
    elif len(set(frames)) != 1:
        reasons.append('different-report-frames')
    if any(not v for v in versions) or len(set(versions)) != 1:
        reasons.append('missing-or-different-versions')
    if len({r['file'] for r in reports}) != len(reports):
        reasons.append('duplicate-report-names')
    if any(r['warnings'] for r in reports):
        reasons.append('parser-warnings')
    result = dict(incident=name, cohort=cohort, eligible=not reasons, exclusion_reasons=reasons,
        reports=[{k: r[k] for k in ('file','path','sha256','bytes','metadata','warnings')} for r in reports],
        root_cause_confirmed=False)
    if reasons:
        return result
    sections = compare_blocks(reports, 'sections', limit=0)
    ring = compare_ring(reports)
    # Separate observed missing categories from differences between present sections.
    result['present_sections'] = [k for k,b in sections.items() if all(v is not None for v in b['row_counts'].values())]
    result['missing_sections'] = [k for k,b in sections.items() if any(v is None for v in b['row_counts'].values())]
    result['differing_sections'] = [k for k in result['present_sections'] if sections[k]['different']]
    result['ring'] = ring
    result['partition_shapes'] = sorted({tuple(sorted(len(g['reports']) for g in d['groups'])) for d in ring['differences']})
    return result


def inventory(archive, current):
    archive, current = Path(archive), Path(current)
    incidents, excluded = [], []
    with zipfile.ZipFile(archive) as outer:
        for member in sorted(outer.infolist(), key=lambda x: x.filename):
            if member.is_dir():
                continue
            if not member.filename.lower().endswith('.zip'):
                excluded.append(dict(member=member.filename, reason='not-incident-zip'))
                continue
            reports = []
            with zipfile.ZipFile(io.BytesIO(outer.read(member))) as inner:
                for entry in sorted(inner.infolist(), key=lambda x: x.filename):
                    if entry.is_dir():
                        continue
                    basename = entry.filename.replace('\\', '/').rsplit('/', 1)[-1]
                    if not re.fullmatch(r'SYNC.*\.TXT', basename, re.I):
                        excluded.append(dict(archive=member.filename, member=entry.filename, reason='not-sync-text'))
                        continue
                    reports.append(parse_report_bytes(inner.read(entry), basename,
                        f'{archive.as_posix()}!{member.filename}!{entry.filename}'))
            incidents.append(summarize_incident(member.filename, reports, 'legacy-version-unverified'))
    paths = sorted(p for p in current.iterdir() if p.is_file() and re.fullmatch(r'SYNC.*\.TXT',p.name,re.I))
    incidents.append(summarize_incident(current.as_posix(), [parse_report(p) for p in paths], 'user-reported-current359'))
    cohorts = {}
    for cohort in sorted({i['cohort'] for i in incidents}):
        group = [i for i in incidents if i['cohort'] == cohort]
        eligible = [i for i in group if i['eligible']]
        present = Counter(s for i in eligible for s in i['present_sections'])
        different = Counter(s for i in eligible for s in i['differing_sections'])
        cohorts[cohort] = dict(incidents=len(group), reports=sum(len(i['reports']) for i in group),
            eligible_incidents=len(eligible), categories={s:dict(present_incidents=present[s],
                differing_incidents=different[s]) for s in sorted(present)})
    with archive.open('rb') as source:
        hasher = hashlib.sha256()
        for chunk in iter(lambda: source.read(1024 * 1024), b''):
            hasher.update(chunk)
        archive_hash = hasher.hexdigest()
    return dict(schema='re-sync-corpus-v1', source_archive_sha256=archive_hash, cohorts=cohorts,
        incidents=incidents, excluded_members=excluded, root_cause_confirmed=False, limitations=[
            'Nested archive names group incidents; no match identities independently establish grouping.',
            'Same frame/version means snapshot-comparable only; it does not verify identical loaded modules or rules.',
            'Legacy and current cohorts are kept separate; category overlap is not common causation or fix evidence.',
            'Section rows use ordinal alignment; missing categories are excluded from difference frequencies.',
            'CRC partition shapes assign no blame; candidate frame mapping remains conditional.',
            'No EXE359 event semantics are applied to historical binaries.',
            'Snapshots cannot recover unrecorded writes, call stacks, or player actions.'])


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--archive',type=Path,required=True)
    p.add_argument('--current',type=Path,required=True)
    p.add_argument('--output',type=Path,required=True)
    args = p.parse_args()
    if args.output.exists():
        raise FileExistsError(args.output)
    result = inventory(args.archive,args.current)
    with args.output.open('x',encoding='utf-8') as out:
        json.dump(result,out,ensure_ascii=False,indent=2)
        out.write('\n')
    print(json.dumps(dict(output=str(args.output),cohorts=result['cohorts'],
        ineligible=[dict(incident=i['incident'],reasons=i['exclusion_reasons'])
            for i in result['incidents'] if not i['eligible']]),ensure_ascii=False))


if __name__ == '__main__':
    main()
