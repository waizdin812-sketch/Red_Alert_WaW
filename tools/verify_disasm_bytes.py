"""Verify dumpbin-style instruction bytes against the selected PE image."""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import struct
from pathlib import Path


LINE = re.compile(r"^\s*([0-9A-Fa-f]{8}):\s+((?:[0-9A-Fa-f]{2}(?:\s+|$))+)")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("disasm", type=Path)
    ap.add_argument("--output", type=Path)
    ap.add_argument("--address", action="append", default=[], help="Report byte identity at one VA, repeatable")
    args = ap.parse_args()
    image = Path("gamemd.exe").read_bytes()
    pe = struct.unpack_from("<I", image, 0x3C)[0]
    if image[pe : pe + 4] != b"PE\0\0":
        raise ValueError("invalid PE signature")
    nsec = struct.unpack_from("<H", image, pe + 6)[0]
    opt_size = struct.unpack_from("<H", image, pe + 20)[0]
    opt = pe + 24
    if struct.unpack_from("<H", image, opt)[0] != 0x10B:
        raise ValueError("expected PE32")
    base = struct.unpack_from("<I", image, opt + 28)[0]
    table = opt + opt_size
    sections = []
    for i in range(nsec):
        off = table + i * 40
        name = image[off : off + 8].split(b"\0", 1)[0].decode("ascii", "replace")
        vsize, va, rawsize, raw = struct.unpack_from("<IIII", image, off + 8)
        sections.append((name, va, vsize, raw, rawsize))

    def to_offset(va: int) -> int | None:
        rva = va - base
        for _, sva, _, raw, rawsize in sections:
            if sva <= rva < sva + rawsize:
                return raw + rva - sva
        return None

    checks = []
    for line_no, line in enumerate(args.disasm.read_text(errors="replace").splitlines(), 1):
        match = LINE.match(line)
        if not match:
            continue
        # The byte column is followed by a mnemonic. Keep only consecutive
        # two-hex-digit tokens from the start of that column.
        byte_tokens = re.match(r"((?:[0-9A-Fa-f]{2}\s+)+)", match.group(2))
        if not byte_tokens:
            continue
        expected = bytes.fromhex(byte_tokens.group(1))
        va = int(match.group(1), 16)
        raw = to_offset(va)
        if raw is None:
            continue
        actual = image[raw : raw + len(expected)]
        checks.append(
            {
                "line": line_no,
                "va": hex(va),
                "file_offset": hex(raw),
                "expected": expected.hex(),
                "actual": actual.hex(),
                "match": actual == expected,
                "section": next((s[0] for s in sections if s[3] <= raw < s[3] + s[4]), None),
            }
        )
    selected = {int(value, 0) for value in args.address}
    if selected:
        checks = [row for row in checks if int(row["va"], 16) in selected]
    mismatch = [row for row in checks if not row["match"]]
    result = {
        "binary_sha256": hashlib.sha256(image).hexdigest(),
        "disassembly": str(args.disasm.resolve()),
        "instruction_records_checked": len(checks),
        "mismatches": len(mismatch),
        "mismatch_examples": mismatch[:20],
        "limitations": [
            "Byte identity ties the text dump to the selected image but does not prove function names, boundaries, or semantics.",
            "The disassembly can omit bytes in non-initialized regions or lines that do not parse as instructions.",
        ],
    }
    payload = json.dumps(result, indent=2)
    if args.output:
        args.output.write_text(payload + "\n", encoding="utf-8")
    else:
        print(payload)


if __name__ == "__main__":
    main()
