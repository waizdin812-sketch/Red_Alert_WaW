"""Extract reproducible disassembly windows for the infantry investigation.

This is intentionally a read-only tool. It does not execute gamemd.exe or
rewrite an IDA/Ghidra database; it binds the output to the input disassembly
SHA-256 and records the exact address windows used by the report.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path


SEEDS = {
    "Infantry_ctor": "00517A50",
    "Infantry_FiringAI_action_selection": "00520888",
    "Infantry_FiringAI_fireframe_selection": "0052094C",
    "Infantry_FiringAI_frame_gate": "005209A0",
    "InfantryType_ctor": "005236A0",
    "Infantry_ReadSequence": "00523D00",
    "Unit_UpdateFiring": "00736DF0",
    "Weapon_selection_candidate": "007415A9",
    "Infantry_destination_candidate": "0051AB5C",
}

# These addresses were previously generated from an external layout map and
# byte-checked against the shipped disassembly. They are not REA/Ghidra
# function-boundary identities; keep that distinction explicit in output.
ADDRESS_IDENTITY = "byte-address-observed-function-identity-unverified"

STRING_KEYS = [
    "Ammo", "Reload", "EmptyReload", "ManualReload", "Sensors", "SensorsSight",
    "DeployFire", "DeployFireWeapon", "Shield", "ForceShield", "Pick", "Deployer", "JumpJet",
]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("disasm", type=Path)
    parser.add_argument("--context", type=int, default=24)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    lines = args.disasm.read_text(encoding="utf-8", errors="replace").splitlines()
    digest = hashlib.sha256(args.disasm.read_bytes()).hexdigest()
    result = {
        "disasm": str(args.disasm),
        "sha256": digest,
        "evidence_authority": "local-disassembly-text",
        "analysis_level": "address-window-only-no-decompiler-or-runtime",
        "seed_identity_status": ADDRESS_IDENTITY,
        "seeds": {},
    }
    for name, address in SEEDS.items():
        matches = [i for i, line in enumerate(lines) if f"{address}:" in line]
        if not matches:
            result["seeds"][name] = {
                "address": address,
                "address_status": "not-found-in-disassembly",
                "identity_status": ADDRESS_IDENTITY,
            }
            continue
        i = matches[0]
        result["seeds"][name] = {
            "address": address,
            "address_status": "instruction-line-observed",
            "identity_status": ADDRESS_IDENTITY,
            "line": i + 1,
            "window": lines[max(0, i - args.context): i + args.context + 1],
        }
    exe = Path("gamemd.exe")
    if exe.exists():
        raw = exe.read_bytes().lower()
        result["gamemd_sha256"] = hashlib.sha256(exe.read_bytes()).hexdigest()
        result["ascii_string_offsets"] = {}
        for key in STRING_KEYS:
            needle = key.lower().encode()
            offsets, pos = [], 0
            while True:
                pos = raw.find(needle, pos)
                if pos < 0:
                    break
                offsets.append(hex(pos))
                pos += 1
            result["ascii_string_offsets"][key] = offsets
    payload = json.dumps(result, ensure_ascii=False, indent=2)
    if args.output:
        args.output.write_text(payload + "\n", encoding="utf-8")
    else:
        print(payload)


if __name__ == "__main__":
    main()
