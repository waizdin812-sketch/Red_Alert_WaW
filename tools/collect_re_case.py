#!/usr/bin/env python3
"""Collect reproducible evidence for one multiplayer RE incident."""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
from datetime import datetime, timezone
from pathlib import Path


DEFAULT_NAMES = [
    "gamemd.exe", "CnCNet-Spawner-NP2.dll", "ddraw.dll", "NPSE2.0.mix",
    "spawn.ini", "spawnmap.ini", "rules/official.ini", "RA2MD.INI",
]


def digest(path: Path) -> dict:
    h = hashlib.sha256()
    size = 0
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            size += len(block)
            h.update(block)
    return {"path": str(path), "bytes": size, "sha256": h.hexdigest()}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--output", type=Path, required=True, help="new evidence directory")
    ap.add_argument("--root", type=Path, default=Path.cwd())
    ap.add_argument("--label", help="player/client label recorded in the manifest")
    ap.add_argument("--sync-dir", type=Path, help="directory containing this client's SYNC*.TXT files")
    ap.add_argument("--sync", action="append", default=[], help="specific SYNC report to copy (repeatable)")
    ap.add_argument("--include", action="append", default=[], help="additional root-relative files to copy (repeatable)")
    ap.add_argument("paths", nargs="*", help="extra files or directories to copy")
    args = ap.parse_args()
    root = args.root.resolve()
    out = args.output.resolve()
    out.mkdir(parents=True, exist_ok=False)
    candidates = list(DEFAULT_NAMES) + args.include + args.paths
    copied = []
    for name in candidates:
        source = (root / name).resolve()
        if not source.exists() or not source.is_file() or source in {p.resolve() for p in copied}:
            continue
        target = out / source.relative_to(root)
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, target)
        copied.append(source)
    sync_dir = (args.sync_dir or root).resolve()
    sync_sources = [Path(p).resolve() for p in args.sync] if args.sync else sorted(sync_dir.glob("SYNC*.TXT"))
    for source in sync_sources:
        if not source.is_file():
            continue
        target = out / "sync" / source.name if args.sync else out / source.name
        if target.exists():
            target = out / "sync" / source.name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, target)
        copied.append(source)
    manifest = {
        "captured_at_utc": datetime.now(timezone.utc).isoformat(),
        "label": args.label,
        "root": str(root),
        "sync_source": str(sync_dir),
        "files": [],
        "notes": [
            "Keep one directory per incident; do not overwrite SYNC files.",
            "Compare gamemd.exe and patch/DLL hashes across all players before interpreting CRC differences.",
            "Review manifest files and add the active map, rules, spawn configuration and relevant plugins with --include when they are stored outside default paths.",
        ],
    }
    for path in sorted(out.rglob("*")):
        if path.is_file() and path.name != "manifest.json":
            item = digest(path)
            item["path"] = path.relative_to(out).as_posix()
            manifest["files"].append(item)
    (out / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(manifest, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
