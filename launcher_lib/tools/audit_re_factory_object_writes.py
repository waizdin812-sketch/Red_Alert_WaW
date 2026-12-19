"""Find executable-byte candidates that write a memory operand at displacement +0x58.

This is an over-approximation for Factory.Object lifecycle sites. It does not
identify object types or prove reachability; every candidate needs context review.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

import capstone
import pefile
from capstone import CS_AC_WRITE, CS_ARCH_X86, CS_MODE_32

EXPECTED_SHA256 = "0dfbfdcb8404f5c43f8689c600f6231adf133399b7d7601d37dda26405a5edba"
IMAGE_BASE = 0x400000
TARGET_DISPLACEMENT = 0x58


def inspect(binary: Path) -> dict:
    raw = binary.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    if digest != EXPECTED_SHA256:
        raise ValueError(f"Unexpected gamemd.exe SHA256: {digest}")

    pe = pefile.PE(data=raw, fast_load=False)
    if pe.OPTIONAL_HEADER.ImageBase != IMAGE_BASE:
        raise ValueError("Unexpected PE image base")

    decoder = capstone.Cs(CS_ARCH_X86, CS_MODE_32)
    decoder.detail = True
    candidates = []
    section_stats = []

    for section in pe.sections:
        if not section.Characteristics & 0x20000000:
            continue
        name = section.Name.rstrip(b"\0").decode("ascii", "replace")
        data = raw[section.PointerToRawData:section.PointerToRawData + section.SizeOfRawData]
        start_va = IMAGE_BASE + section.VirtualAddress
        decoded_bytes = 0
        decoded_instructions = 0
        undecodable_offsets = []
        cursor = 0
        while cursor < len(data):
            decoded = next(decoder.disasm(data[cursor:cursor + 15], start_va + cursor, count=1), None)
            if decoded is None:
                undecodable_offsets.append(cursor)
                cursor += 1
                continue
            ins = decoded
            decoded_bytes += ins.size
            decoded_instructions += 1
            for index, operand in enumerate(ins.operands):
                if operand.type != capstone.x86.X86_OP_MEM:
                    continue
                mem = operand.mem
                if mem.disp != TARGET_DISPLACEMENT or not operand.access & CS_AC_WRITE:
                    continue
                candidates.append({
                    "va": hex(ins.address),
                    "rva": hex(ins.address - IMAGE_BASE),
                    "file_offset": hex(section.PointerToRawData + ins.address - start_va),
                    "section": name,
                    "bytes": ins.bytes.hex(),
                    "instruction": f"{ins.mnemonic} {ins.op_str}",
                    "destination_operand_index": index,
                    "base_register": ins.reg_name(mem.base) if mem.base else None,
                    "index_register": ins.reg_name(mem.index) if mem.index else None,
                    "scale": mem.scale,
                    "operand_size": operand.size,
                })
            cursor += ins.size
        section_stats.append({
            "section": name,
            "va": hex(start_va),
            "raw_size": len(data),
            "decoded_bytes_total": decoded_bytes,
            "decoded_instruction_count": decoded_instructions,
            "undecodable_byte_count": len(undecodable_offsets),
            "undecodable_offsets_sample": [hex(offset) for offset in undecodable_offsets[:64]],
        })

    pe.close()
    return {
        "schema": "re-factory-object-write-candidates-v1",
        "binary": str(binary.resolve()),
        "sha256": digest,
        "image_base": hex(IMAGE_BASE),
        "filter": {
            "executable_sections_only": True,
            "memory_operand_displacement": hex(TARGET_DISPLACEMENT),
            "capstone_write_access_required": True,
        },
        "section_stats": section_stats,
        "candidate_count": len(candidates),
        "candidates": candidates,
        "limitations": [
            "Linear disassembly is not a control-flow or function-boundary proof.",
            "A +0x58 field can belong to any object type; candidates are not identified as Factory writes.",
            "Writes through computed pointers, aliases, helpers, or different displacements are not found.",
            "The list does not prove the candidate instruction executes in a game session.",
            "The current executable contains extension sections and is not a clean-original comparison.",
        ],
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--binary", type=Path, default=Path("gamemd.exe"))
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error(f"Refusing to overwrite {args.output}")
    result = inspect(args.binary)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("x", encoding="utf-8") as stream:
        json.dump(result, stream, indent=2)
        stream.write("\n")
    print(json.dumps({
        "output": str(args.output),
        "sha256": result["sha256"],
        "candidate_count": result["candidate_count"],
        "sections": len(result["section_stats"]),
    }))


if __name__ == "__main__":
    main()
