"""Map gamemd.exe rule-key string bytes through PE sections.

This is structural evidence only: a string's presence and VA do not prove
that native code reads it or that infantry can use the associated feature.
"""
from __future__ import annotations

import hashlib
import json
import argparse
import struct
from pathlib import Path


KEYS = (
    "Ammo", "Reload", "EmptyReload", "ManualReload", "Sensors",
    "SensorsSight", "DeployFire", "DeployFireWeapon", "Shield",
    "ForceShield", "Pick", "Deployer", "JumpJet",
)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    path = Path("gamemd.exe")
    data = path.read_bytes()
    pe = struct.unpack_from("<I", data, 0x3C)[0]
    if data[pe : pe + 4] != b"PE\0\0":
        raise ValueError("Missing PE signature")
    section_count = struct.unpack_from("<H", data, pe + 6)[0]
    optional_size = struct.unpack_from("<H", data, pe + 20)[0]
    optional = pe + 24
    magic = struct.unpack_from("<H", data, optional)[0]
    if magic != 0x10B:
        raise ValueError(f"Expected PE32, got optional-header magic {magic:#x}")
    image_base = struct.unpack_from("<I", data, optional + 28)[0]
    entry_rva = struct.unpack_from("<I", data, optional + 16)[0]
    section_table = optional + optional_size
    sections = []
    for index in range(section_count):
        offset = section_table + index * 40
        name = data[offset : offset + 8].split(b"\0", 1)[0].decode("ascii", "replace")
        virtual_size, virtual_address, raw_size, raw_offset = struct.unpack_from(
            "<IIII", data, offset + 8
        )
        sections.append(
            {
                "name": name,
                "virtual_address": virtual_address,
                "virtual_size": virtual_size,
                "raw_offset": raw_offset,
                "raw_size": raw_size,
                "characteristics": struct.unpack_from("<I", data, offset + 36)[0],
            }
        )

    strings: dict[str, list[dict[str, str | None]]] = {}
    for key in KEYS:
        needle = key.encode("ascii")
        records = []
        start = 0
        while (file_offset := data.find(needle, start)) >= 0:
            section = next(
                (
                    row
                    for row in sections
                    if row["raw_offset"] <= file_offset < row["raw_offset"] + row["raw_size"]
                ),
                None,
            )
            if section is None:
                records.append({"file_offset": hex(file_offset), "rva": None, "va": None, "section": None})
            else:
                rva = section["virtual_address"] + file_offset - section["raw_offset"]
                records.append(
                    {
                        "file_offset": hex(file_offset),
                        "rva": hex(rva),
                        "va": hex(image_base + rva),
                        "section": section["name"],
                    }
                )
            start = file_offset + 1
        strings[key] = records

    result = {
        "artifact": str(path.resolve()),
        "sha256": hashlib.sha256(data).hexdigest(),
        "format": "PE32",
        "image_base": hex(image_base),
        "entry_rva": hex(entry_rva),
        "entry_va": hex(image_base + entry_rva),
        "sections": [
            {
                **row,
                "virtual_address": hex(row["virtual_address"]),
                "virtual_size": hex(row["virtual_size"]),
                "raw_offset": hex(row["raw_offset"]),
                "raw_size": hex(row["raw_size"]),
                "characteristics": hex(row["characteristics"]),
            }
            for row in sections
        ],
        "rule_key_strings": strings,
        "limitation": "String bytes and their mapped addresses do not prove a code reference or infantry behavior.",
    }
    payload = json.dumps(result, indent=2)
    if args.output:
        args.output.write_text(payload + "\n", encoding="utf-8")
    else:
        print(payload)


if __name__ == "__main__":
    main()
