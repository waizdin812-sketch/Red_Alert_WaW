"""Compare two GUI JSONL sessions and print a compact evidence report."""

from __future__ import annotations

import argparse
import json
from pathlib import Path


def load(path):
    events = []
    for number, line in enumerate(Path(path).read_text(encoding="utf-8").splitlines(), 1):
        try:
            value = json.loads(line)
            if isinstance(value, dict):
                events.append(value)
        except json.JSONDecodeError as exc:
            events.append({"event": "invalid_json", "line": number,
                           "error": str(exc)})
    return events


def first(events, name):
    return next((item for item in events if item.get("event") == name), {})


def values(events, name, field):
    return [item.get(field) for item in events
            if item.get("event") == name and field in item]


def summarize(path):
    events = load(path)
    attached = (first(events, "attached") or first(events, "attached_basic") or
                first(events, "np2_unsupported"))
    samples = [item for item in events if item.get("event") == "sample"]
    mismatches = []
    for sample in samples:
        for item in sample.get("observed_mismatches") or []:
            mismatches.append(item.get("block"))
    return {
        "path": str(path),
        "mode": first(events, "session_start").get("mode"),
        "config": first(events, "user_config"),
        "exe_sha256": attached.get("exe_sha256"),
        "dll_sha256": attached.get("dll_sha256"),
        "dll_present": attached.get("dll_present", bool(attached.get("dll_sha256"))),
        "np2_unsupported": len([item for item in events
                                 if item.get("event") == "np2_unsupported"]),
        "game_ids": sorted(set(values(samples, "sample", "game_id"))),
        "headers": sorted(set(values(samples, "sample", "header"))),
        "xor_keys": sorted(set(values(samples, "sample", "xor_key"))),
        "sample_frames": [item.get("frame") for item in samples if "frame" in item],
        "endpoint_sets": [item.get("endpoints") for item in samples if item.get("endpoints")],
        "mismatch_blocks": sorted(set(mismatches)),
        "spawn_sha256": {item.get("name"): item.get("sha256") for item in events
                          if item.get("event") == "spawn_snapshot"},
        "generated_spawn": first(events, "spawn_generated"),
        "udp_poll_count": len([item for item in events if item.get("event") == "network_poll"]),
        "exit_codes": values(events, "process_exit", "exit_code"),
        "launcher_exit_codes": values(events, "launcher_process_exit", "returncode"),
        "trace": first(events, "network_trace_file"),
        "np2_missing": len([item for item in events if item.get("event") == "np2_missing"]),
        "attach_retries": len([item for item in events if item.get("event") == "attach_retry"]),
        "windows_application_errors": first(events, "windows_application_errors"),
        "errors": [item for item in events if item.get("event") in
                    {"error", "watch_error", "launcher_error", "read_error"}],
    }


def compare(left, right):
    differences = []
    for key in ("exe_sha256", "dll_sha256", "dll_present", "game_ids", "headers",
                "xor_keys", "spawn_sha256", "exit_codes", "np2_missing",
                "np2_unsupported", "launcher_exit_codes"):
        if left.get(key) != right.get(key):
            differences.append({"field": key, "left": left.get(key), "right": right.get(key)})
    if left.get("mismatch_blocks") or right.get("mismatch_blocks"):
        differences.append({"field": "mismatch_blocks",
                            "left": left.get("mismatch_blocks"),
                            "right": right.get("mismatch_blocks")})
    for field in ("map_source_sha256", "map_source_type", "map_entry_hash",
                  "map_entry_size", "map_sha256", "spawnmap_sha256",
                  "game_id", "peer_ip", "port", "ai_count"):
        left_value = left.get("generated_spawn", {}).get(field)
        right_value = right.get("generated_spawn", {}).get(field)
        if left_value != right_value:
            differences.append({"field": f"generated_spawn.{field}",
                                "left": left_value, "right": right_value})
    return differences


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("left", type=Path)
    parser.add_argument("right", type=Path)
    parser.add_argument("--json", action="store_true", help="输出 JSON")
    args = parser.parse_args()
    left, right = summarize(args.left), summarize(args.right)
    result = {"left": left, "right": right, "differences": compare(left, right)}
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0
    print(f"LEFT  {left['path']} mode={left['mode']} dll={left['dll_sha256'] or 'none'}")
    print(f"RIGHT {right['path']} mode={right['mode']} dll={right['dll_sha256'] or 'none'}")
    if not result["differences"]:
        print("没有发现关键字段差异；仍需检查原始事件和 network.etl。")
    else:
        for item in result["differences"]:
            print(f"DIFF {item['field']}: {item['left']!r} != {item['right']!r}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
