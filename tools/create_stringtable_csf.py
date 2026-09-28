"""Build the small Ares string table used by the launcher distribution.

The game loads stringtable00.csf through stringtable99.csf after ra2md.csf.
Values use the Westwood CSF XOR-0xFF UTF-16LE encoding.
"""

from __future__ import annotations

import struct
from pathlib import Path


STRINGS = {
    "TXT_MAPSNAP": "截取游戏地图",
    "TXT_RallyPoint": "部署建筑集结点",
}


def build_csf(strings: dict[str, str]) -> bytes:
    records = bytearray()
    for label, value in strings.items():
        name = label.encode("ascii")
        encoded = value.encode("utf-16le")
        encrypted = bytes(byte ^ 0xFF for byte in encoded)
        records += b" LBL"
        records += struct.pack("<I", 1)  # label has a value
        records += struct.pack("<I", len(name)) + name
        records += b" RTS"
        records += struct.pack("<I", len(value)) + encrypted

    count = len(strings)
    # signature, version, label count, value count, unused, language (0=English)
    header = struct.pack("<4sIIIII", b" FSC", 3, count, count, 0, 0)
    return header + records


if __name__ == "__main__":
    output = Path(__file__).resolve().parents[1] / "stringtable00.csf"
    output.write_bytes(build_csf(STRINGS))
    print(f"wrote {output} ({output.stat().st_size} bytes)")
