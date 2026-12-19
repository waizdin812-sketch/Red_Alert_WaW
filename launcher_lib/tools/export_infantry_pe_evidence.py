"""Read explicit PE windows and pointers; verify optional Ghidra instruction bytes.

Run with conda run -n waw2. Linear Capstone windows do not establish function
boundaries, reachability, field ownership, or runtime behavior.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import struct
from pathlib import Path

import capstone
import pefile

EXPECTED_SHA256 = "0dfbfdcb8404f5c43f8689c600f6231adf133399b7d7601d37dda26405a5edba"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--binary", type=Path, default=Path("gamemd.exe"))
    parser.add_argument("--window", action="append", default=[], help="VA:LENGTH, both decimal or 0x-prefixed")
    parser.add_argument("--slot", action="append", default=[], help="VTABLE_VA:SLOT_OFFSET")
    parser.add_argument("--cstring", action="append", default=[], help="VA of a NUL-terminated ASCII string (max 256 bytes)")
    parser.add_argument("--walk", action="append", default=[], help="VA entry for bounded direct control-flow traversal; calls are recorded, not traversed")
    parser.add_argument("--max-instructions", type=int, default=12000)
    parser.add_argument("--ghidra-export", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if not 1 <= args.max_instructions <= 100000:
        parser.error("--max-instructions must be 1..100000")
    if args.output.exists():
        parser.error(f"Refusing to overwrite evidence: {args.output}")
    raw = args.binary.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    if digest != EXPECTED_SHA256:
        raise ValueError(f"Unexpected binary SHA256: {digest}")
    pe = pefile.PE(data=raw, fast_load=True)
    base = pe.OPTIONAL_HEADER.ImageBase
    decoder = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
    decoder.detail = True
    sections = []
    for section in pe.sections:
        sections.append({"name": section.Name.rstrip(b"\0").decode("ascii"),
                         "va": base + section.VirtualAddress,
                         "virtual_size": section.Misc_VirtualSize,
                         "file_offset": section.PointerToRawData,
                         "raw_size": section.SizeOfRawData,
                         "executable": bool(section.Characteristics & 0x20000000)})

    def read(va: int, length: int) -> tuple[bytes, int, str]:
        for section in sections:
            relative = va - section["va"]
            if 0 <= relative and relative + length <= section["raw_size"]:
                offset = section["file_offset"] + relative
                data = raw[offset:offset + length]
                if len(data) != length:
                    raise ValueError(f"Truncated file read at {va:#x}")
                return data, offset, section["name"]
        raise ValueError(f"Window is not wholly file-backed in one section: {va:#x}:{length:#x}")

    windows = []
    for spec in args.window:
        va, length = (int(item, 0) for item in spec.split(":"))
        if not 0 < length <= 65536:
            raise ValueError("Window length must be 1..65536")
        data, offset, section = read(va, length)
        instructions = []
        for instruction in decoder.disasm(data, va):
            entry = {"va": hex(instruction.address), "bytes": instruction.bytes.hex(),
                     "mnemonic": instruction.mnemonic, "operands": instruction.op_str}
            if instruction.group(capstone.CS_GRP_JUMP) or instruction.group(capstone.CS_GRP_CALL):
                entry["immediate_targets"] = [hex(op.imm) for op in instruction.operands
                                              if op.type == capstone.x86.X86_OP_IMM]
            instructions.append(entry)
        decoded = sum(len(bytes.fromhex(item["bytes"])) for item in instructions)
        windows.append({"va": hex(va), "length": length, "file_offset": hex(offset),
                        "section": section, "bytes": data.hex(),
                        "sha256": hashlib.sha256(data).hexdigest(),
                        "decoded_bytes": decoded, "undecoded_tail_bytes": length - decoded,
                        "instructions": instructions})
    slots = []
    for spec in args.slot:
        table, slot = (int(item, 0) for item in spec.split(":"))
        data, offset, section = read(table + slot, 4)
        slots.append({"table_va": hex(table), "slot": hex(slot),
                      "pointer_va": hex(table + slot), "file_offset": hex(offset),
                      "section": section, "bytes": data.hex(),
                      "target": hex(struct.unpack("<I", data)[0])})
    strings = []
    for spec in args.cstring:
        va = int(spec, 0)
        data = bytearray()
        for index in range(256):
            byte, offset, section = read(va + index, 1)
            data.extend(byte)
            if byte == b"\0":
                break
        else:
            raise ValueError(f"String at {va:#x} has no NUL in 256 bytes")
        _, offset, section = read(va, len(data))
        strings.append({"va": hex(va), "file_offset": hex(offset), "section": section,
                        "bytes": data.hex(), "ascii": bytes(data[:-1]).decode("ascii")})
    walks = []
    for spec in args.walk:
        entry = int(spec, 0)
        pending = [entry]
        visited = {}
        issues = []
        while pending and len(visited) < args.max_instructions:
            va = pending.pop()
            if va in visited:
                continue
            section = next((s for s in sections if s["va"] <= va < s["va"] + s["raw_size"]), None)
            if section is None or not section["executable"]:
                issues.append({"va": hex(va), "reason": "non-executable or non-file-backed target"})
                visited[va] = {"va": hex(va), "status": "unresolved"}
                continue
            data, offset, _ = read(va, min(15, section["va"] + section["raw_size"] - va))
            instruction = next(decoder.disasm(data, va, count=1), None)
            if instruction is None:
                issues.append({"va": hex(va), "reason": "undecodable instruction"})
                visited[va] = {"va": hex(va), "status": "unresolved"}
                continue
            next_va = va + instruction.size
            successors = []
            row = {"va": hex(va), "file_offset": hex(offset), "section": section["name"],
                   "bytes": instruction.bytes.hex(), "mnemonic": instruction.mnemonic,
                   "operands": instruction.op_str, "memory_operands": []}
            for operand in instruction.operands:
                if operand.type == capstone.x86.X86_OP_MEM:
                    row["memory_operands"].append({"base": instruction.reg_name(operand.mem.base),
                                                  "index": instruction.reg_name(operand.mem.index),
                                                  "displacement": operand.mem.disp,
                                                  "size": operand.size, "access": operand.access})
            if instruction.group(capstone.CS_GRP_CALL):
                row["call_target"] = (hex(instruction.operands[0].imm)
                                      if instruction.operands[0].type == capstone.x86.X86_OP_IMM
                                      else "indirect")
                successors.append(next_va)
            elif instruction.group(capstone.CS_GRP_JUMP):
                if instruction.operands[0].type == capstone.x86.X86_OP_IMM:
                    successors.append(instruction.operands[0].imm)
                else:
                    issues.append({"va": hex(va), "reason": "indirect jump not resolved"})
                if instruction.mnemonic not in {"jmp", "ljmp"}:
                    successors.append(next_va)
            elif instruction.group(capstone.CS_GRP_RET) or instruction.group(capstone.CS_GRP_IRET):
                row["terminal"] = "return"
            elif instruction.mnemonic in {"int3", "ud2", "hlt"}:
                row["terminal"] = instruction.mnemonic
                issues.append({"va": hex(va), "reason": "trap/stop instruction"})
            else:
                successors.append(next_va)
            row["successors"] = [hex(target) for target in successors]
            visited[va] = row
            pending.extend(target for target in successors if target not in visited)
        occupied = {}
        overlaps = []
        for address, row in sorted(visited.items()):
            for byte_address in range(address, address + len(bytes.fromhex(row.get("bytes", "")))):
                if byte_address in occupied and occupied[byte_address] != address:
                    overlaps.append({"byte_va": hex(byte_address),
                                     "first_instruction": hex(occupied[byte_address]),
                                     "second_instruction": hex(address)})
                occupied[byte_address] = address
        walks.append({"entry": hex(entry), "instruction_count": len(visited),
                      "overlapping_instruction_bytes": overlaps,
                      "limit_hit": bool(pending), "issues": issues,
                      "instructions": [visited[va] for va in sorted(visited)],
                      "assumptions": ["Follow direct branches; explore both conditional successors without proving feasibility.",
                                      "Treat calls as returning to fall-through; do not explore callee bodies.",
                                      "Do not use Ghidra function boundaries or synthetic tail-call classifications.",
                                      "Indirect branches, register values and runtime self-modification remain unresolved."]})
    verification = None
    if args.ghidra_export:
        exported = args.ghidra_export.read_bytes()
        text = exported.decode("utf-8")
        if f"SHA256={digest}" not in text or "EXPORT_COMPLETE" not in text:
            raise ValueError("Ghidra export lacks matching identity or completion marker")
        checks = []
        for match in re.finditer(r"^INSN ([0-9a-fA-F]+) ([0-9a-fA-F]+) (.+)$", text, re.M):
            va = int(match[1], 16)
            expected = bytes.fromhex(match[2])
            actual, offset, section = read(va, len(expected))
            checks.append({"va": hex(va), "file_offset": hex(offset), "section": section,
                           "ghidra_bytes": expected.hex(), "file_bytes": actual.hex(),
                           "match": expected == actual})
        if not checks:
            raise ValueError("Ghidra export contained no instruction records")
        declared = re.search(r"^EXPORT_COMPLETE functions=(\d+) instructions=(\d+)\s*$", text, re.M)
        if declared is None or int(declared[2]) != len(checks):
            raise ValueError("Ghidra declared instruction count differs from parsed records")
        if len(re.findall(r"^INSN ", text, re.M)) != len(checks):
            raise ValueError("Unparsed Ghidra instruction line")
        verification = {"path": str(args.ghidra_export),
                        "sha256": hashlib.sha256(exported).hexdigest(),
                        "records": len(checks), "unique_addresses": len({row["va"] for row in checks}),
                        "mismatches": sum(not row["match"] for row in checks),
                        "checks": checks}
    result = {"schema": "infantry-pe-evidence-v1",
              "binary_path": str(args.binary.resolve()), "binary_sha256": digest,
              "image_base": hex(base), "capstone_version": capstone.__version__,
              "pefile_version": pefile.__version__, "sections": sections,
              "windows": windows, "slots": slots, "strings": strings, "walks": walks, "ghidra_verification": verification,
              "limitations": ["Linear windows are explicit byte ranges, not proven functions or paths.",
                                "Pointer values do not prove runtime dispatch or class labels.",
                                "Matching instructions do not prove decompiler control-flow completeness.",
                                "Current EXE contains extension sections; this is not a clean-original comparison."]}
    with args.output.open("x", encoding="utf-8") as stream:
        json.dump(result, stream, ensure_ascii=False, indent=2)
        stream.write("\n")
    print(json.dumps({"output": str(args.output), "sha256": digest,
                      "windows": len(windows), "slots": len(slots),
                      "walks": [{"entry": w["entry"], "instructions": w["instruction_count"],
                                 "issues": len(w["issues"]), "limit_hit": w["limit_hit"]} for w in walks],
                      "verified_instructions": None if verification is None else verification["records"],
                      "mismatches": None if verification is None else verification["mismatches"]}))
    if verification and verification["mismatches"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
