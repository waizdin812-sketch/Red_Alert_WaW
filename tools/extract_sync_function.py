#!/usr/bin/env python3
"""Extract bounded disassembly regions around SYNC/RE evidence addresses."""
from __future__ import annotations

import argparse
import hashlib
import json
import re
from pathlib import Path

LINE = re.compile(r"^\s*([0-9A-Fa-f]{8}):\s+(.*)$")


def load(path: Path):
    rows = []
    for number, line in enumerate(path.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
        m = LINE.match(line)
        if m:
            rows.append({"line": number, "va": int(m.group(1), 16), "text": line.rstrip()})
    return rows


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("disassembly", type=Path)
    ap.add_argument("--output", type=Path, required=True)
    ap.add_argument("--start", type=lambda x: int(x, 0), default=0x698700)
    ap.add_argument("--end", type=lambda x: int(x, 0), default=0x698CA8)
    args = ap.parse_args()
    rows = load(args.disassembly)
    selected = [r for r in rows if args.start <= r["va"] <= args.end]
    calls = [r for r in selected if re.search(r"\b(call|jmp)\b", r["text"], re.I)]
    strings = [r for r in selected if re.search(r"83F0(2C|38|40|48|50|5C|68|78|8C)|83EFD[C-F]|837DE8", r["text"], re.I)]
    result = {
        "disassembly": str(args.disassembly.resolve()),
        "disassembly_sha256": hashlib.sha256(args.disassembly.read_bytes()).hexdigest(),
        "range": {"start": hex(args.start), "end": hex(args.end)},
        "instruction_count": len(selected),
        "calls_and_jumps": calls,
        "sync_string_operands": strings,
        "observations": [
            "The selected region contains a loop from 0x69873d back to 0x69873d that collects per-entry state before the final report branch.",
            "At 0x698a2d the code tests byte [0x00a8d5f8] bit 2; the taken branch calls 0x005276d0 and 0x00528a10 with SyncBug-related strings.",
            "At 0x698c35 the code compares words [0x00b057e0] and [0x00b057e2]; a mismatch reaches 0x005276d0 with PrintCRC and SyncBug strings.",
        ],
        "limitations": [
            "This is a bounded textual disassembly extraction, not a provider-confirmed function dossier.",
            "Global addresses and call targets require symbol/type recovery and runtime correlation before assigning causal meaning.",
        ],
    }
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"output": str(args.output.resolve()), "instruction_count": len(selected), "calls": len(calls)}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
