"""Audit the current Spawner DLL hook table around sync diagnostics."""
from __future__ import annotations

import argparse
import hashlib
import json
import struct
from pathlib import Path

import pefile

EXPECTED_SHA256 = "a0c23ecf5d0f83d826153de7ed29d955b40b5a25a28fa52dcfa0580cc4404c9a"
FACTORY_RANGE = (0x4CA430, 0x4CA573)
SYNC_REPORT_RANGE = (0x64DEA0, 0x650A89)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dll", type=Path, default=Path("CnCNet-Spawner-NP2.dll"))
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()

    raw = args.dll.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    if digest != EXPECTED_SHA256:
        raise ValueError(f"Unexpected Spawner DLL SHA256: {digest}")
    pe = pefile.PE(data=raw, fast_load=False)
    section = next((s for s in pe.sections if s.Name.rstrip(b"\0") == b".syhks00"), None)
    if section is None or section.SizeOfRawData % 16:
        raise ValueError("Missing or malformed .syhks00 hook table")

    hooks = []
    for offset in range(section.PointerToRawData,
                        section.PointerToRawData + section.SizeOfRawData, 16):
        address, size, name_ptr = struct.unpack_from("<III", raw, offset)
        if not name_ptr:
            continue
        if name_ptr < pe.OPTIONAL_HEADER.ImageBase:
            raise ValueError(f"Hook name pointer is not a VA at file offset {offset:#x}")
        name = pe.get_string_at_rva(name_ptr - pe.OPTIONAL_HEADER.ImageBase)
        if not name:
            raise ValueError(f"Hook name is not a NUL-terminated string at {name_ptr:#x}")
        hooks.append({"address": address, "size": size,
                      "name": name.decode("ascii", "replace")})

    exports = set()
    if hasattr(pe, "DIRECTORY_ENTRY_EXPORT"):
        exports = {
            symbol.name.decode("ascii", "replace")
            for symbol in pe.DIRECTORY_ENTRY_EXPORT.symbols
            if symbol.name
        }
    hook_names = [hook["name"] for hook in hooks]
    duplicate_names = sorted({name for name in hook_names if hook_names.count(name) > 1})

    def overlaps(hook, bounds):
        start, end = bounds
        return hook["address"] < end and hook["address"] + hook["size"] > start

    result = {
        "dll_path": str(args.dll),
        "sha256": digest,
        "hook_count": len(hooks),
        "export_count": len(exports),
        "hook_names_missing_from_exports": sorted(set(hook_names) - exports),
        "duplicate_hook_names": duplicate_names,
        "syhks00_raw_size": section.SizeOfRawData,
        "direct_hook_overlaps": {
            "factory_diagnostic": [h for h in hooks if overlaps(h, FACTORY_RANGE)],
            "sync_report_writer": [h for h in hooks if overlaps(h, SYNC_REPORT_RANGE)],
        },
        "network_and_sync_hooks": [
            h for h in hooks if any(word in h["name"].lower() for word in (
                "network", "event", "protocolzero", "responsetime", "queueaimultiplayer",
                "sync", "exception", "crc"))
        ],
        "coverage_note": (
            "The result covers declared .syhks00 entry points only. It does not enumerate "
            "one-time patches applied by hook bodies, runtime code writes, or behavior "
            "indirectly affecting simulation state."
        ),
    }
    rendered = json.dumps(result, indent=2)
    if args.output:
        with args.output.open("x", encoding="utf-8") as output:
            output.write(rendered + "\n")
    print(rendered)


if __name__ == "__main__":
    main()
