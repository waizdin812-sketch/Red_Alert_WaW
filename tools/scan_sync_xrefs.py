#!/usr/bin/env python3
"""Find gamemd.exe sync-related strings and literal .text pointer references."""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import struct
from pathlib import Path

from capstone import Cs, CS_ARCH_X86, CS_MODE_32
from capstone.x86 import X86_OP_IMM

KEYWORDS = (
    "SYNC", "OUT_OF_SYNC", "FRAMESYNC", "FrameSendRate", "MaxAhead",
    "Writing sync data", "Frame sync stalls", "CRC", "Resending framesync",
)


def pe_sections(data: bytes):
    pe = struct.unpack_from("<I", data, 0x3C)[0]
    count = struct.unpack_from("<H", data, pe + 6)[0]
    opt_size = struct.unpack_from("<H", data, pe + 20)[0]
    opt = pe + 24
    base = struct.unpack_from("<I", data, opt + 28)[0]
    table = opt + opt_size
    sections = []
    for i in range(count):
        off = table + 40 * i
        name = data[off:off + 8].split(b"\0", 1)[0].decode("ascii", "replace")
        vsize, va, rawsize, raw = struct.unpack_from("<IIII", data, off + 8)
        sections.append({"name": name, "va": va, "raw": raw, "size": rawsize, "vsize": vsize})
    return base, sections


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("binary", type=Path)
    ap.add_argument("--output", type=Path)
    args = ap.parse_args()
    data = args.binary.read_bytes()
    base, sections = pe_sections(data)
    text = next(s for s in sections if s["name"] == ".text")
    decoder = Cs(CS_ARCH_X86, CS_MODE_32)
    decoder.detail = True
    hits = []
    def file_offset_to_va(offset: int) -> int | None:
        for section in sections:
            if section["raw"] <= offset < section["raw"] + section["size"]:
                return base + section["va"] + offset - section["raw"]
        return None
    for match in re.finditer(rb"[ -~]{4,}\0", data):
        pos = match.start()
        raw = match.group()[:-1]
        try:
            value = raw.decode("ascii")
        except UnicodeDecodeError:
            value = ""
        if value and any(k.lower() in value.lower() for k in KEYWORDS):
            va = file_offset_to_va(pos)
            if va is None:
                continue
            pointer = struct.pack("<I", va)
            refs = []
            cursor = text["raw"]
            limit = cursor + text["size"]
            while True:
                ref = data.find(pointer, cursor, limit)
                if ref < 0:
                    break
                ref_va = file_offset_to_va(ref)
                instruction_offset = ref - 1
                instruction_va = file_offset_to_va(instruction_offset)
                instruction_bytes = data[instruction_offset:min(limit, ref + 4)]
                decoded = next(decoder.disasm(instruction_bytes, instruction_va or 0, count=1), None)
                refs.append({
                    "operand_va": hex(ref_va if ref_va is not None else ref),
                    "instruction_candidate_va": hex(instruction_va) if instruction_va is not None else None,
                    "bytes": instruction_bytes.hex(),
                    "decoded": ({"mnemonic": decoded.mnemonic, "op_str": decoded.op_str, "size": decoded.size}
                                if decoded else None),
                    "references_string": bool(decoded and any(op.type == X86_OP_IMM and op.imm == va for op in decoded.operands)),
                })
                cursor = ref + 1
            hits.append({"string": value, "string_va": hex(va), "text_pointer_refs": refs})
    result = {
        "binary": str(args.binary.resolve()),
        "sha256": hashlib.sha256(data).hexdigest(),
        "image_base": hex(base),
        "keyword_strings": hits,
        "limitations": [
            "Only NUL-delimited ASCII strings are searched.",
            "Literal pointer references and Capstone local decoding are static candidates; function boundaries and semantic roles are not established.",
            "The disassembly text records only instruction rows it produced; omitted addresses may be data, padding, or unlisted instruction regions.",
            "Indirect/encoded references are omitted; validate call paths and function boundaries with a native analysis provider.",
        ],
    }
    payload = json.dumps(result, ensure_ascii=False, indent=2) + "\n"
    if args.output:
        args.output.write_text(payload, encoding="utf-8")
    else:
        print(payload)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
