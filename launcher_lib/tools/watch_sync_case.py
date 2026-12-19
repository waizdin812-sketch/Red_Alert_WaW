#!/usr/bin/env python3
"""Low-intrusion watcher that archives SYNC reports when a game session writes them."""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import time
from datetime import datetime, timezone
from pathlib import Path


def digest(path: Path) -> dict:
    h = hashlib.sha256()
    size = 0
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            size += len(block)
            h.update(block)
    return {"path": str(path), "bytes": size, "sha256": h.hexdigest()}


def process_snapshot(root: Path) -> dict:
    result = {"captured_at_utc": datetime.now(timezone.utc).isoformat(), "root": str(root)}
    try:
        import psutil
        result["processes"] = []
        for proc in psutil.process_iter(("pid", "name", "exe", "cmdline", "create_time")):
            if (proc.info.get("name") or "").lower() in {"gamemd.exe", "syringe.exe", "ra2md.exe", "yuri.exe"}:
                result["processes"].append(proc.info)
    except Exception as exc:
        result["process_error"] = str(exc)
    return result


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", type=Path, required=True, help="game directory containing SYNC*.TXT")
    ap.add_argument("--output", type=Path, required=True, help="new archive directory")
    ap.add_argument("--label", default="client", help="client label")
    ap.add_argument("--interval", type=float, default=1.0)
    ap.add_argument("--once", action="store_true", help="archive currently present reports and exit")
    args = ap.parse_args()
    root, out = args.root.resolve(), args.output.resolve()
    if not root.is_dir():
        ap.error(f"game root does not exist: {root}")
    out.mkdir(parents=True, exist_ok=False)
    seen: dict[str, tuple[int, int]] = {}
    captured_by_name = {}
    def scan() -> int:
        count = 0
        for source in sorted(root.glob("SYNC*.TXT")):
            try:
                stat = source.stat()
                key = (stat.st_size, stat.st_mtime_ns)
                if seen.get(source.name) == key:
                    continue
                target = out / "sync" / f"{source.stem}-{len(captured_by_name.get(source.name, [])):02d}{source.suffix}"
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(source, target)
                record = digest(target)
                record["source"] = str(source)
                captured_by_name.setdefault(source.name, []).append(record)
                seen[source.name] = key
                count += 1
            except OSError:
                continue
        return count
    scan()
    if args.once:
        status = "completed"
    else:
        status = "watching"
        try:
            while True:
                scan()
                time.sleep(max(args.interval, 0.1))
        except KeyboardInterrupt:
            status = "stopped"
    captured = [record for records in captured_by_name.values() for record in records]
    manifest = {"tool": "watch_sync_case", "status": status, "label": args.label,
                "root": str(root), "files": captured, "process": process_snapshot(root)}
    (out / "watch-manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"output": str(out), "status": status, "captured": len(captured)}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
