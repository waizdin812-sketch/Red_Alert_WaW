"""Verify Fuck_RE hook sites against the current game executable before build."""
from __future__ import annotations

import argparse
from pathlib import Path

import pefile


# Bytes are read from the current repository gamemd.exe (NPSE 2.0 #359,
# Syringe-reported CRC 08635171). Re-check these when the executable changes.
EXPECTED = {
    0x55DDA5: bytes.fromhex("e8 86 66 07 00"),  # call 005D4430
    0x55DDAA: bytes.fromhex("a1 38 b2 a8 00"),  # next instruction boundary
    0x55DE81: bytes.fromhex("89 15 84 ed a8 00"),  # store next simulation frame
    0x64DEA0: bytes.fromhex("55 8b ec 83 e4 f8"),
    0x6516F0: bytes.fromhex("81 ec a4 03 00 00"),
}


def verify(path: Path) -> dict[str, object]:
    pe = pefile.PE(str(path), fast_load=True)
    image_base = pe.OPTIONAL_HEADER.ImageBase
    observed: dict[str, str] = {}
    failures: list[str] = []
    raw = path.read_bytes()
    for address, expected in EXPECTED.items():
        rva = address - image_base
        try:
            offset = pe.get_offset_from_rva(rva)
        except pefile.PEFormatError:
            failures.append(f"0x{address:08X}: RVA is not mapped")
            continue
        actual = raw[offset:offset + len(expected)]
        observed[f"0x{address:08X}"] = actual.hex(" ")
        if actual != expected:
            failures.append(
                f"0x{address:08X}: expected {expected.hex(' ')}, got {actual.hex(' ')}"
            )
    if image_base != 0x400000:
        failures.append(f"unexpected image base 0x{image_base:X}")
    return {
        "path": str(path.resolve()),
        "image_base": f"0x{image_base:08X}",
        "timestamp": f"0x{pe.FILE_HEADER.TimeDateStamp:08X}",
        "size": len(raw),
        "observed": observed,
        "ok": not failures,
        "failures": failures,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("executable", nargs="?", type=Path,
                        default=Path(__file__).resolve().parents[2] / "gamemd.exe")
    result = verify(parser.parse_args().executable)
    print(result)
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
