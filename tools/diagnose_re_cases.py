#!/usr/bin/env python3
"""Aggregate incident directories into ranked multiplayer desync findings."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from analyze_sync import read_report, row_identity


def case_report(case: Path) -> dict:
    # A case is laid out as one child directory per client. Ignore reports
    # stored directly at case root to avoid counting staged/generated files.
    report_paths = sorted(p for child in case.iterdir() if child.is_dir() and child.name != "analysis"
                          for p in child.rglob("SYNC*.TXT")) if case.exists() else []
    reports = [read_report(p) for p in report_paths]
    for report, path in zip(reports, report_paths):
        report["file"] = path.relative_to(case).as_posix()
    if len(reports) < 2:
        return {"case": str(case), "status": "insufficient-sync-files", "players": len(reports)}
    metadata = {}
    client_names = {r["file"].split("/", 1)[0] for r in reports}
    for key in sorted({k for r in reports for k in r["metadata"]}):
        metadata[key] = {r["file"]: r["metadata"].get(key) for r in reports}
    dynamic = []
    for section in sorted({s for r in reports for s in r["sections"]}):
        aligned = {}
        for report in reports:
            counts = {}
            mapping = {}
            for line in report["sections"].get(section, []):
                base = row_identity(line, 0)[:2]
                occurrence = counts.get(base, 0)
                counts[base] = occurrence + 1
                mapping[(*base, occurrence)] = line
            aligned[report["file"]] = mapping
        identities = sorted(set.union(*(set(mapping) for mapping in aligned.values())))
        first = None
        for identity in identities:
            values = {name: mapping.get(identity, "<missing>") for name, mapping in aligned.items()}
            if len(set(values.values())) > 1:
                counts = {value: sum(v == value for v in values.values()) for value in set(values.values())}
                largest_group = max(counts.values())
                first = {"identity": list(identity), "values": values,
                         "outlier_players": [name for name, value in values.items() if counts[value] < largest_group]}
                break
        if first:
            dynamic.append({"section": section, "kind": "first-sorted-identity-difference", **first})
    file_hashes = {}
    for pattern in ("gamemd.exe", "CnCNet-Spawner-NP2.dll", "ddraw.dll", "NPSE2.0.mix", "rules/official.ini", "RA2MD.INI"):
        by_client = {}
        for manifest in sorted(case.rglob("manifest.json")):
            if manifest.parent.name == "analysis":
                continue
            try:
                payload = json.loads(manifest.read_text(encoding="utf-8"))
                # Older manifests were sometimes plain lists, while current ones
                # use {files: [{path, sha256}, ...]}.
                entries = _read_manifest_entries(payload)
                for item in entries:
                    # Legacy manifests sometimes store full digest records as
                    # a list, or simple filename -> hash mappings as an object.
                    if not isinstance(item, dict):
                        continue
                    item_path = item.get("path", item.get("name", ""))
                    digest = item.get("sha256", item.get("hash"))
                    if not isinstance(item_path, str) or not isinstance(digest, str):
                        continue
                    normalized = item_path.replace("\\", "/").lstrip("./")
                    if normalized == pattern or normalized.endswith("/" + pattern):
                        relative_parts = manifest.relative_to(case).parts
                        client = relative_parts[0] if relative_parts else manifest.parent.name
                        by_client.setdefault(client, set()).add(digest)
            except (OSError, json.JSONDecodeError, KeyError):
                pass
        if by_client:
            client_hashes = {client: sorted(hashes) for client, hashes in sorted(by_client.items())}
            ambiguous = [client for client, hashes in client_hashes.items() if len(hashes) > 1]
            unique_cross_client = {hashes[0] for hashes in client_hashes.values() if len(hashes) == 1}
            file_hashes[pattern] = {
                "by_client": client_hashes,
                "missing_clients": sorted(client_names - set(client_hashes)),
                "ambiguous_clients": ambiguous,
                "unique": sorted(unique_cross_client),
                "consistent": not ambiguous and not (client_names - set(client_hashes)) and len(unique_cross_client) == 1,
                "cross_client_mismatch": not ambiguous and len(unique_cross_client) > 1,
            }
    classification = "simulation-state-divergence"
    if any(x["cross_client_mismatch"] for x in file_hashes.values()):
        classification = "artifact-or-configuration-mismatch"
    elif dynamic and len(dynamic[0]["outlier_players"]) == 1:
        classification = "single-client-priority-clue"
    return {
        "case": str(case),
        "status": "analyzed",
        "players": len(reports),
        "frame_values": sorted({r["metadata"].get("frames") for r in reports}),
        "metadata_differences": {k: v for k, v in metadata.items() if len(set(v.values())) > 1},
        "section_difference_clues": dynamic[:12],
        "artifact_hashes": file_hashes,
        "classification": classification,
        "evidence_limits": [
            "SYNC reports show end-of-run state and do not prove which instruction first caused divergence.",
            "Rows are aligned by best-effort content identity and duplicate occurrence; the first sorted identity per section is a navigation clue, not a temporal first-divergence measurement.",
            "A single-client outlier is a prioritization clue, not proof of causality.",
            "Artifact hashes are only comparable when each player's manifest was collected separately.",
        ],
    }


def summarize_cases(cases: list[dict]) -> dict:
    analyzed = [case for case in cases if case.get("status") == "analyzed"]
    section_counts = {}
    artifact_mismatch_counts = {}
    for case in analyzed:
        for clue in case.get("section_difference_clues", []):
            section_counts[clue["section"]] = section_counts.get(clue["section"], 0) + 1
        for artifact, record in case.get("artifact_hashes", {}).items():
            if record.get("cross_client_mismatch", False):
                artifact_mismatch_counts[artifact] = artifact_mismatch_counts.get(artifact, 0) + 1
    return {
        "incident_count": len(cases),
        "analyzed_incident_count": len(analyzed),
        "insufficient_incident_count": len(cases) - len(analyzed),
        "recurrent_differing_sections": sorted(section_counts.items(), key=lambda item: (-item[1], item[0])),
        "recurrent_artifact_mismatches": sorted(artifact_mismatch_counts.items(), key=lambda item: (-item[1], item[0])),
        "interpretation": "Recurrence ranks where to investigate across incidents; it does not establish a causal mechanism.",
    }


def _read_manifest_entries(payload):
    if isinstance(payload, dict):
        entries = payload.get("files", [])
        # Support compact legacy {relative/path: sha256} maps.
        if not entries and all(isinstance(value, str) for value in payload.values()):
            return [{"path": key, "sha256": value} for key, value in payload.items()]
        return entries if isinstance(entries, list) else []
    return payload if isinstance(payload, list) else []


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("cases", nargs="+", type=Path, help="incident directories containing SYNC*.TXT")
    ap.add_argument("--output", type=Path, required=True)
    args = ap.parse_args()
    cases = [case_report(p) for p in args.cases]
    result = {"tool": "diagnose_re_cases", "summary": summarize_cases(cases), "cases": cases}
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"output": str(args.output.resolve()), "case_count": len(result["cases"])}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
