#!/usr/bin/env python3
"""Build a compact cross-version index of legacy RE SYNC reports in a ZIP."""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import zipfile
from collections import Counter
from pathlib import PurePosixPath


SECTION_RE = re.compile(r"^\*+\s*(.*?)\s*CRCs?\s*\*+$", re.I)
META_RE = re.compile(r"^(Version|Short Version|Release Build|Frames)\s*:?\s*(.*)$", re.I)


def parse_report(name: str, raw: bytes) -> dict:
    text = raw.decode("utf-8", errors="replace")
    metadata: dict[str, str] = {}
    sections: dict[str, list[str]] = {}
    active: str | None = None
    for line in text.splitlines():
        stripped = line.strip()
        m = META_RE.match(stripped)
        if m:
            metadata[m.group(1).lower()] = m.group(2).strip()
        m = SECTION_RE.match(stripped)
        if m:
            active = m.group(1).strip() or "unnamed"
            sections.setdefault(active, [])
        elif active and stripped:
            sections[active].append(stripped)
    return {
        "file": name,
        "sha256": hashlib.sha256(raw).hexdigest(),
        "metadata": metadata,
        "sections": {
            section: hashlib.sha256("\n".join(lines).encode("utf-8")).hexdigest()
            for section, lines in sections.items()
        },
    }


def build(path: str) -> dict:
    events = []
    excluded_members = []
    with zipfile.ZipFile(path) as archive:
        for event_name in sorted(n for n in archive.namelist() if n.lower().endswith(".zip")):
            reports = []
            with zipfile.ZipFile(archive.open(event_name)) as event_zip:
                for member in sorted(n for n in event_zip.namelist() if PurePosixPath(n).name.lower().startswith("sync") and not n.endswith("/")):
                    if not member.lower().endswith('.txt'):
                        excluded_members.append({'archive':event_name,'member':member,'reason':'not a text report'})
                        continue
                    reports.append(parse_report(PurePosixPath(member).name, event_zip.read(member)))
            frames = sorted({r["metadata"].get("frames") for r in reports if r["metadata"].get("frames")})
            versions = sorted({r["metadata"].get("version") or r["metadata"].get("short version") for r in reports if r["metadata"].get("version") or r["metadata"].get("short version")})
            section_names = sorted({s for r in reports for s in r["sections"]})
            differing = [s for s in section_names if len({r["sections"].get(s) for r in reports}) > 1]
            events.append({
                "archive": event_name,
                "reports": reports,
                "report_count": len(reports),
                "frames": frames,
                "versions": versions,
                "frame_consistent": len(reports)>=2 and len(frames)==1 and all(r['metadata'].get('frames') for r in reports),
                "version_consistent": len(reports)>=2 and len(versions)==1 and all(r['metadata'].get('version') or r['metadata'].get('short version') for r in reports),
                "different_sections": differing,
            })
    valid = [e for e in events if e["frame_consistent"] and e["version_consistent"]]
    frequencies = Counter(section for event in valid for section in event["different_sections"])
    return {
        "source_archive": path,
        "events": len(events),
        "reports": sum(e["report_count"] for e in events),
        "report_count_note": "Only SYNC-prefixed .txt members count as reports. The previous 94 count incorrectly included SYNC355.0.jpg; there are 93 text reports. See excluded_members.",
        "excluded_members": excluded_members,
        "interpretation": "Legacy end-state section differences are cross-version search clues. They do not establish the first divergence, root cause, or whether version 359 fixed an issue.",
        "pattern_population": {"same_frame_same_version_events": len(valid), "section_difference_frequency": dict(sorted(frequencies.items(), key=lambda item: (-item[1], item[0])))},
        "events_detail": events,
        "triage_join": {
            "rule": "Align runtime records only within the SAME match using CRC source frame (event_frame-delay), not report frame or event frame alone. Never join different matches by frame number. Historical sections suggest investigation categories only.",
            "runtime_fields": ["frame", "event_frame", "event_slot", "event_type", "event_id", "local_crc", "event_crc", "first_divergence", "crc_checkpoints"],
            "decision": "Mark a legacy pattern as persisting in 359 only after the same category is observed in 359 runtime evidence and a controlled reproduction; mark fixed only after a comparable controlled test no longer reproduces it.",
        },
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive")
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    result = build(args.archive)
    with open(args.output, "w", encoding="utf-8", newline="\n") as output:
        json.dump(result, output, ensure_ascii=False, indent=2)
        output.write("\n")
    print(json.dumps({"output": args.output, "events": result["events"], "reports": result["reports"], "patterns": result["pattern_population"]}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
