#!/usr/bin/env python3
"""Align JSONL debugger snapshots from multiple clients and find first divergence."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

ALIGNMENT_FIELDS = {"frame", "address"}


def load(path: Path) -> list[dict]:
    rows = []
    for number, line in enumerate(path.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
        if not line.strip():
            continue
        try:
            item = json.loads(line)
        except json.JSONDecodeError as exc:
            raise ValueError(f"{path}:{number}: invalid JSONL: {exc}") from exc
        if not isinstance(item, dict) or "address" not in item or "frame" not in item:
            raise ValueError(f"{path}:{number}: record must contain address and frame")
        rows.append(item)
    return rows


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("logs", nargs="+", type=Path)
    ap.add_argument("--output", type=Path, required=True)
    args = ap.parse_args()
    all_logs = [load(path) for path in args.logs]
    by_key = []
    for rows in all_logs:
        # Preserve repeated hits at one breakpoint/frame by aligning their
        # occurrence order instead of silently keeping only the last record.
        counts: dict[tuple[str, str], int] = {}
        mapping = {}
        for row in rows:
            base = (str(row["frame"]), str(row["address"]))
            occurrence = counts.get(base, 0)
            counts[base] = occurrence + 1
            mapping[(*base, occurrence)] = row
        by_key.append(mapping)
    keys = sorted(set.union(*(set(mapping) for mapping in by_key)), key=lambda x: (int(x[0], 0) if str(x[0]).startswith("0x") else int(x[0]), x[1], int(x[2])))
    first = None
    differences = []
    for key in keys:
        rows = [mapping.get(key) for mapping in by_key]
        if any(row is None for row in rows):
            item = {"frame": key[0], "address": key[1], "occurrence": key[2],
                    "missing_clients": [args.logs[i].stem for i, row in enumerate(rows) if row is None],
                    "present_clients": [args.logs[i].stem for i, row in enumerate(rows) if row is not None],
                    "kind": "missing-hit"}
            differences.append(item)
            if first is None:
                first = item
            continue
        fields = {}
        field_names = set.union(*(set(row) for row in rows)) - ALIGNMENT_FIELDS
        for field in sorted(field_names):
            values = [row.get(field, "<missing-field>") for row in rows]
            if len({json.dumps(value, sort_keys=True, ensure_ascii=False) for value in values}) > 1:
                fields[field] = values
        if fields:
            item = {"frame": key[0], "address": key[1], "occurrence": key[2],
                    "kind": "field-difference", "fields": fields}
            differences.append(item)
            if first is None:
                first = item
    result = {
        "logs": [str(path.resolve()) for path in args.logs],
        "records_per_client": [len(rows) for rows in all_logs],
        "frames_per_client": [
            {"min": min((int(str(row["frame"]), 0) if str(row["frame"]).lower().startswith("0x") else int(row["frame"])) for row in rows),
             "max": max((int(str(row["frame"]), 0) if str(row["frame"]).lower().startswith("0x") else int(row["frame"])) for row in rows)} if rows else None
            for rows in all_logs
        ],
        "addresses_per_client": [sorted({str(row["address"]) for row in rows}) for rows in all_logs],
        "aligned_keys": len(keys),
        "aligned_union_keys": len(keys),
        "shared_keys": len(set.intersection(*(set(mapping) for mapping in by_key))),
        "first_divergence": first,
        "differences": differences[:100],
        "interpretation": (
            "The union alignment reports both missing hits and unequal fields. Missing hits can also result from logging gaps, "
            "different breakpoint coverage or different execution paths. The earliest reported observation is a triage boundary, "
            "not proof of the causal instruction."
        ),
    }
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"output": str(args.output.resolve()), "aligned_keys": len(keys), "first_divergence": first}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
