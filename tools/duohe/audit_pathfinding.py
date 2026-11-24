"""Produce a conservative static call/read/write audit for pathfinding candidates.

Addresses are VAs in the pinned gamemd.exe. This is triage, not a claim that
every function boundary or indirect-call target has been recovered.
"""
from pathlib import Path
import json
import re

import capstone
import pefile

from audit_baseline import HERE, ROOT, sha


SEEDS = {
    "foot_update_pathfinding": 0x4D3920,
    "map_find_nearby": 0x56DC20,
    "path_region_update_candidate": 0x56C510,
    "zone_update_candidate": 0x586990,
    "movement_legal": 0x4834A0,
    "cell_legal": 0x578540,
    "near_cell_search": 0x56E7C0,
    "zone_predicate_candidate": 0x578460,
    "zone_predicate_inner_candidate": 0x578390,
    "region_scan_candidate": 0x586780,
    "region_update_candidate": 0x586FC0,
    "path_compare_candidate": 0x56D230,
    "side_effect_candidate_47d2b0": 0x47D2B0,
    "side_effect_candidate_584550": 0x584550,
}
MAX_BYTES = 0x5000


def main():
    raw = (ROOT / "gamemd.exe").read_bytes()
    pe = pefile.PE(data=raw)
    base = pe.OPTIONAL_HEADER.ImageBase
    cs = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
    cs.detail = True
    sections = [s for s in pe.sections if s.Characteristics & 0x20000000]

    def executable(va):
        rva = va - base
        return any(s.VirtualAddress <= rva < s.VirtualAddress + s.Misc_VirtualSize for s in sections)

    # Recover reachable basic blocks for each seed. Direct calls are recorded but
    # not followed here; callers may opt into recursive call-graph traversal.
    functions = {}
    for name, start in SEEDS.items():
        pending = [start]
        decoded = {}
        while pending:
            block = pending.pop()
            if block in decoded or not executable(block):
                continue
            code = pe.get_data(block - base, min(MAX_BYTES, 0x1000))
            for ins in cs.disasm(code, block):
                if ins.address in decoded:
                    break
                decoded[ins.address] = ins
                next_address = ins.address + ins.size
                if ins.mnemonic in ("ret", "retf", "iret"):
                    break
                if ins.mnemonic == "jmp":
                    if ins.operands and ins.operands[0].type == capstone.x86.X86_OP_IMM:
                        target = ins.operands[0].imm
                        if executable(target):
                            pending.append(target)
                    break
                if ins.mnemonic.startswith("j") and ins.mnemonic != "jmp":
                    if ins.operands and ins.operands[0].type == capstone.x86.X86_OP_IMM:
                        target = ins.operands[0].imm
                        if executable(target):
                            pending.append(target)
                if ins.mnemonic in ("call",) and ins.operands and ins.operands[0].type == capstone.x86.X86_OP_IMM:
                    # Calls return to the next instruction; do not walk into callee.
                    pass
            # Linear decode terminates at control-transfer instructions above.
        functions[name] = [decoded[address] for address in sorted(decoded)]

    reverse = {address: name for name, address in SEEDS.items()}
    result = {"exe_sha256": sha(raw), "image_base": hex(base),
              "method_limits": ["reachable basic blocks are recovered from candidate entry; indirect jumps remain unresolved",
                                "linear decoding may cross data or neighboring functions where control flow permits",
                                "indirect calls are not resolved",
                                "absolute memory operands are recorded as addresses, not semantic globals",
                                "candidate names describe audit roles, not confirmed original symbols"],
              "functions": {}}
    for name, rows in functions.items():
        calls, absolute_reads, absolute_writes, indirect_calls = [], [], [], []
        for ins in rows:
            if ins.mnemonic in ("call", "jmp") and ins.operands and ins.operands[0].type == capstone.x86.X86_OP_IMM:
                target = ins.operands[0].imm
                if ins.mnemonic == "call":
                    calls.append({"at": hex(ins.address), "target": hex(target),
                                  "known_seed": reverse.get(target), "executable": executable(target)})
            if ins.mnemonic == "call" and ins.operands and ins.operands[0].type != capstone.x86.X86_OP_IMM:
                indirect_calls.append({"at": hex(ins.address), "operand": ins.op_str})
            for operand in ins.operands:
                if operand.type != capstone.x86.X86_OP_MEM:
                    continue
                mem = operand.mem
                if mem.base == 0 and mem.index == 0 and mem.disp:
                    rec = {"at": hex(ins.address), "address": hex(mem.disp & 0xFFFFFFFF),
                           "instruction": f"{ins.mnemonic} {ins.op_str}"}
                    if ins.mnemonic.startswith(("mov", "stos", "xchg", "add", "sub", "inc", "dec", "and", "or", "xor", "cmpxchg")) and operand == ins.operands[0]:
                        absolute_writes.append(rec)
                    else:
                        absolute_reads.append(rec)
        result["functions"][name] = {
            "start": hex(SEEDS[name]), "reachable_min": hex(rows[0].address) if rows else None,
            "reachable_max": hex(rows[-1].address + rows[-1].size) if rows else None,
            "instruction_count": len(rows), "calls": calls, "indirect_calls": indirect_calls,
            "absolute_reads": absolute_reads, "absolute_writes": absolute_writes,
            "has_x87_or_sse": any(re.match(r"^(f|sse|movss|movups|movaps)", i.mnemonic) for i in rows),
        }
    out = HERE / "pathfinding_audit.json"
    out.write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps({name: {"instructions": data["instruction_count"],
                             "calls": len(data["calls"]), "indirect_calls": len(data["indirect_calls"]),
                             "absolute_reads": len(data["absolute_reads"]),
                             "absolute_writes": len(data["absolute_writes"])}
                      for name, data in result["functions"].items()}, indent=2))


if __name__ == "__main__":
    main()
