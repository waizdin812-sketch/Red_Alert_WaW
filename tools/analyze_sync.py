#!/usr/bin/env python3
"""Compare Red Alert/Yuri's Revenge SYNC reports and rank divergence clues."""
from __future__ import annotations

import argparse
import hashlib
import json
import re
from pathlib import Path


SECTION_RE = re.compile(r"^\*+\s*(.*?)\s*CRCs?\s*\*+$", re.I)
KEY_RE = re.compile(r"^(Version|Short Version|Release Build|FrameSendRate|Frames|Average FPS|Max MaxAhead|Latency setting|Game speed setting|CPU)\b:?\s*(.*)$", re.I)
COORD_RE = re.compile(r"^COORD:")


def read_report(path: Path) -> dict:
    raw = path.read_bytes()
    text = raw.decode("utf-8", errors="replace")
    lines = text.splitlines()
    metadata = {}
    sections = {}
    current = None
    for line in lines:
        m = SECTION_RE.match(line.strip())
        if m:
            current = m.group(1).strip() or "unnamed"
            sections[current] = []
            continue
        m = KEY_RE.match(line.strip())
        if m:
            metadata[m.group(1).lower()] = m.group(2).strip()
        if current and line.strip():
            sections[current].append(line.rstrip())
    return {
        "file": path.name,
        "sha256": hashlib.sha256(raw).hexdigest(),
        "bytes": len(raw),
        "lines": len(lines),
        "metadata": metadata,
        "sections": sections,
        "unit_lines": sum(1 for line in lines if COORD_RE.match(line.strip())),
    }


def row_identity(line: str, occurrence: int) -> tuple[str, str, int]:
    """Build a conservative identity for report rows; keep duplicates ordered."""
    text = line.strip()
    match = re.match(r"^(\d{5})\s+([0-9a-fA-F]{8})$", text)
    if match:
        # CRC value is the state being compared; index groups like entities.
        return "indexed-crc", match.group(1), occurrence
    if text.upper().startswith("COORD:"):
        return "coord", text.split(":", 1)[1].strip(), occurrence
    if text.startswith("Object "):
        return "object", text.split(":", 1)[0], occurrence
    if ":" in text:
        label = text.split(":", 1)[0].strip().lower()
        return "label", label, occurrence
    return "text", text, occurrence


def compare(reports: list[dict]) -> dict:
    keys = sorted({k for r in reports for k in r["metadata"]})
    metadata_diffs = {
        k: {r["file"]: r["metadata"].get(k) for r in reports}
        for k in keys
        if len({r["metadata"].get(k) for r in reports}) > 1
    }
    section_names = sorted({s for r in reports for s in r["sections"]})
    section_diffs = {}
    first_differences = {}
    for name in section_names:
        rows = {r["file"]: r["sections"].get(name, []) for r in reports}
        values = {file: hashlib.sha256("\n".join(lines).encode()).hexdigest() for file, lines in rows.items()}
        if len(set(values.values())) > 1:
            section_diffs[name] = values
            aligned = {}
            for file, lines in rows.items():
                occurrence_counts: dict[tuple[str, str], int] = {}
                mapping = {}
                for line in lines:
                    base = row_identity(line, 0)[:2]
                    occurrence = occurrence_counts.get(base, 0)
                    occurrence_counts[base] = occurrence + 1
                    mapping[(*base, occurrence)] = line
                aligned[file] = mapping
            keys = sorted(set.union(*(set(mapping) for mapping in aligned.values())))
            for key in keys:
                at_key = {file: mapping.get(key, "<missing>") for file, mapping in aligned.items()}
                if len(set(at_key.values())) > 1:
                    first_differences[name] = {"identity": list(key), "values": at_key}
                    break
    return {
        "reports": reports,
        "metadata_differences": metadata_diffs,
        "section_differences": section_diffs,
        "first_section_differences": first_differences,
        "interpretation": [
            "CPU/vendor differences are environment evidence, not proof of simulation divergence.",
            "Section rows align by best-effort content identity plus duplicate occurrence, not absolute row number; identity can remain ambiguous when labels repeat or entity lists shift.",
            "The first differing dynamic section row is an actionable boundary clue, not proof of causality.",
            "Repeat with identical binaries, rules, map, spawn and settings; then capture frame-indexed state before changing fixes.",
        ],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("paths", nargs="*", type=Path, help="SYNC*.TXT files (defaults to SYNC*.TXT)")
    parser.add_argument("--json", type=Path, help="write machine-readable report")
    args = parser.parse_args()
    paths = args.paths or sorted(Path.cwd().glob("SYNC*.TXT"))
    if len(paths) < 2:
        parser.error("provide at least two SYNC files")
    result = compare([read_report(p) for p in paths])
    print(json.dumps(result, ensure_ascii=False, indent=2))
    if args.json:
        args.json.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
