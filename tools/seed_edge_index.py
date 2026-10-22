"""Build a bounded direct-edge index around verified seed addresses."""
from __future__ import annotations

import json
import re
import argparse
from pathlib import Path

SEEDS = {
    "Infantry_ctor": "00517A50",
    "FiringAI_action": "00520888",
    "FiringAI_fireframe": "0052094C",
    "FiringAI_gate": "005209A0",
    "InfantryType_ctor": "005236A0",
    "Infantry_ReadSequence": "00523D00",
    "Unit_UpdateFiring": "00736DF0",
    "Weapon_selection": "007415A9",
    "Infantry_destination": "0051AB5C",
}
ADDR = re.compile(r"^\s*([0-9A-Fa-f]{8}):")
EDGE = re.compile(r"\b(?:call|jmp|j[a-z]+)\s+([0-9A-Fa-f]{8})\b", re.I)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--output", type=Path)
    args = ap.parse_args()
    lines = Path("Ares/small_Ares/gamemd.disasm.txt").read_text(errors="replace").splitlines()
    locations: dict[str, int] = {}
    incoming: dict[str, list[dict[str, object]]] = {v: [] for v in SEEDS.values()}
    for index, line in enumerate(lines):
        address = ADDR.match(line)
        if address:
            locations[address.group(1).upper()] = index
        edge = EDGE.search(line)
        if edge and edge.group(1).upper() in incoming:
            incoming[edge.group(1).upper()].append({"line": index + 1, "text": line.strip()})
    result = {"authority": "local-dumpbin-text", "limitations": ["Direct textual branches only; indirect calls, function boundaries and semantics remain unknown."], "seeds": {}}
    for name, address in SEEDS.items():
        i = locations.get(address)
        outgoing = []
        if i is not None:
            for line in lines[i : min(len(lines), i + 120)]:
                match = EDGE.search(line)
                if match:
                    outgoing.append({"target": match.group(1).upper(), "text": line.strip()})
        result["seeds"][name] = {"address": address, "line": i + 1 if i is not None else None, "incoming": incoming[address], "outgoing_window": outgoing}
    payload = json.dumps(result, indent=2)
    if args.output:
        args.output.write_text(payload + "\n", encoding="utf-8")
    else:
        print(payload)


if __name__ == "__main__":
    main()
