"""Scan dumpbin-style gamemd disassembly for literal rule-key addresses.

The result is a bounded textual xref candidate list. It is not a substitute
for a disassembler's relocation/xref graph: indirect references and aliases
remain unknown.
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("disasm", type=Path)
    ap.add_argument("mapping", type=Path)
    ap.add_argument("--output", type=Path)
    ap.add_argument("--context", type=int, default=2)
    args = ap.parse_args()
    mapping = json.loads(args.mapping.read_text(encoding="utf-8"))
    lines = args.disasm.read_text(encoding="utf-8", errors="replace").splitlines()
    all_hits: dict[str, list[dict[str, object]]] = {}
    address_owners: dict[str, list[str]] = {}
    for key, records in mapping["rule_key_strings"].items():
        for rec in records:
            va = rec.get("va")
            if not va:
                continue
            address_owners.setdefault(va[2:].upper().lstrip("0") or "0", []).append(key)
        all_hits[key] = []
    # One linear pass; a dynamic regex keeps analysis bounded for the large dump.
    token_re = re.compile(r"(?i)(?<![0-9a-f])(?:0x)?([0-9a-f]{6,8})h?(?![0-9a-f])")
    line_refs: dict[int, set[str]] = {}
    for i, line in enumerate(lines):
        for match in token_re.finditer(line):
            value = match.group(1).lstrip("0") or "0"
            for key in address_owners.get(value, ()):
                line_refs.setdefault(i, set()).add(key)
    for i, keys in line_refs.items():
        context = [x.strip() for x in lines[max(0, i-args.context):i+args.context+1]]
        for key in keys:
            all_hits[key].append({"line": i + 1, "text": lines[i].strip(), "context": context})
    result = {
        "disassembly": str(args.disasm.resolve()),
        "mapping": str(args.mapping.resolve()),
        "authority": "local-dumpbin-text",
        "analysis_level": "literal-address-candidate-xrefs",
        "xrefs": all_hits,
        "limitations": [
            "A literal address match is not proof of a semantic rule read.",
            "Indirect references, encoded pointers, and compiler transformations are not recovered.",
            "Function identity and call graph require a native analysis provider.",
        ],
    }
    payload = json.dumps(result, ensure_ascii=False, indent=2)
    if args.output:
        args.output.write_text(payload + "\n", encoding="utf-8")
    else:
        print(payload)


if __name__ == "__main__":
    main()
