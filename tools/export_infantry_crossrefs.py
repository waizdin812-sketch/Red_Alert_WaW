"""Export byte-addressed read/write references to infantry-related fields.

This indexes the checked-in disassembly text only. It does not infer function
boundaries or field semantics and never modifies the executable.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
from pathlib import Path


FIELD_LABELS = {
    "000006C0": "InfantryType pointer candidate",
    "000006DB": "Infantry deploy/state byte candidate",
    "0000068D": "Infantry fire/action latch candidate",
    "00000674": "Foot destination pointer candidate",
    "000002B4": "current target/weapon context candidate",
    "000005A4": "action-state related object field candidate",
    "00000E3C": "Infantry type sequence/config pointer candidate",
    "00000E40": "Infantry type action/config pointer candidate",
    "00000E44": "Infantry type action/config pointer candidate",
    "00000E48": "Infantry type action/config pointer candidate",
    "00000CD5": "IsGattling type flag (loader-mapped)",
    "00000C9D": "Sensors type flag (loader-mapped)",
    "000005F0": "SensorsSight type radius (loader-mapped)",
    "00000680": "Ammo type limit candidate",
    "00000684": "Ammo reload threshold candidate",
    "000002FC": "Techno instance Ammo candidate",
    "00000D24": "ManualReload type flag (loader-mapped)",
    "000000E4": "first weapon candidate pointer",
    "000000E8": "second weapon candidate pointer",
    "00000D28": "weapon selection type flag candidate",
    "00000D29": "weapon selection type flag candidate",
    "00000D2D": "weapon selection type flag candidate",
    "00000D6A": "target filter type flag candidate",
}

INSTR_RE = re.compile(r"^\s*([0-9A-Fa-f]{8}):\s+((?:[0-9A-Fa-f]{2}\s+)+)([A-Za-z][A-Za-z0-9.]*)\s*(.*?)\s*$")
MEM_RE = re.compile(r"\[([a-z]{2,3})\s*\+\s*([0-9A-Fa-f]{1,8})h?\]", re.I)


def classify(mnemonic: str, operands: str, offset: str) -> str:
    m = mnemonic.lower().split()[0] if mnemonic else ""
    # Only classify basic x86 destination/source forms. Keep other references
    # explicitly ambiguous because a textual displacement can be an immediate.
    if m == "lea":
        return "address-calculation"
    if m in {"cmp", "test"}:
        return "read-compare"
    if m in {"mov", "movzx", "movsx"}:
        left = operands.split(",", 1)[0].strip().lower() if "," in operands else ""
        return "write" if re.search(r"\bptr\s*\[", left) else "read"
    if m in {"add", "sub", "and", "or", "xor", "imul", "inc", "dec"}:
        return "read-modify-write-candidate"
    return "reference-semantics-unclassified"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("disasm", type=Path)
    ap.add_argument("--output", type=Path, required=True)
    ap.add_argument("--window", type=int, default=12)
    args = ap.parse_args()

    raw = args.disasm.read_bytes()
    lines = raw.decode("utf-8", errors="replace").splitlines()
    parsed = []
    for idx, line in enumerate(lines):
        match = INSTR_RE.match(line)
        if match:
            parsed.append((idx, match.group(1).upper(), match.group(3) + " " + match.group(4), line.strip()))

    references: dict[str, list[dict[str, str | int]]] = {key: [] for key in FIELD_LABELS}
    for pos, (line_idx, va, body, original) in enumerate(parsed):
        parts = body.split(None, 1)
        mnemonic = parts[0] if parts else ""
        operands = parts[1] if len(parts) > 1 else ""
        for match in MEM_RE.finditer(operands):
            base = match.group(1).lower()
            if base == "esp":
                continue
            disp = match.group(2).upper().zfill(8)
            if disp not in references:
                continue
            before = parsed[max(0, pos - args.window):pos]
            # A light grouping hint only; do not report it as a function boundary.
            prior_call = next((item for item in reversed(before) if item[2].lower().startswith("call ")), None)
            references[disp].append({
                "va": "0x" + va,
                "line": line_idx + 1,
                "instruction": original,
                "base_register": base,
                "access_hint": classify(mnemonic, operands, disp),
                "nearest_prior_call_within_window": ("0x" + prior_call[1]) if prior_call else None,
            })

    result = {
        "schema": "gamemd-infantry-crossrefs-v1",
        "authority": "checked-in-disassembly-text; byte identity independently audited",
        "analysis_level": "instruction-reference-index; no function-boundary or runtime claims",
        "executable_sha256": hashlib.sha256(Path("gamemd.exe").read_bytes()).hexdigest(),
        "disassembly_path": str(args.disasm),
        "disassembly_sha256": hashlib.sha256(raw).hexdigest(),
        "fields": {
            key: {
                "label_hint": FIELD_LABELS[key],
                "reference_count": len(references[key]),
                "references": references[key],
            }
            for key in FIELD_LABELS
        },
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({key: len(value) for key, value in references.items()}, indent=2))


if __name__ == "__main__":
    main()
