"""Remove only the 15 audited Syringe registrations from the known DLL.

Keeps function bodies and unrelated dynamic patches intact. No game execution.
Creates an exact backup and a JSON change report before replacing the input.
"""
import argparse
import hashlib
import json
from pathlib import Path
import struct


EXPECTED_SHA256 = "a0c23ecf5d0f83d826153de7ed29d955b40b5a25a28fa52dcfa0580cc4404c9a"


def digest(data):
    return hashlib.sha256(data).hexdigest()


class PE:
    def __init__(self, data):
        self.data = data
        assert data[:2] == b"MZ"
        pe = self.u32(60)
        assert data[pe:pe+4] == b"PE\0\0"
        self.optional = pe + 24
        assert self.u16(self.optional) == 0x10B
        self.base = self.u32(self.optional + 28)
        table = self.optional + self.u16(pe + 20)
        self.sections = [
            struct.unpack_from("<8sIIII", data, table + i*40)
            for i in range(self.u16(pe + 6))
        ]

    def u16(self, offset):
        return struct.unpack_from("<H", self.data, offset)[0]

    def u32(self, offset):
        return struct.unpack_from("<I", self.data, offset)[0]

    def offset(self, rva):
        for _, virtual_size, address, raw_size, raw in self.sections:
            if address <= rva < address + max(virtual_size, raw_size):
                return raw + rva - address
        raise ValueError(f"Unmapped RVA {rva:#x}")

    def hooks(self):
        rows = []
        section = next(s for s in self.sections if s[0].rstrip(b"\0") == b".syhks00")
        _, _, address, size, raw = section
        for index in range(0, size - 15, 16):
            offset = raw + index
            game, length, name, _ = struct.unpack_from("<IIII", self.data, offset)
            if name:
                name_offset = self.offset(name - self.base)
                end = self.data.index(b"\0", name_offset)
                rows.append(dict(name=self.data[name_offset:end].decode("ascii"),
                                 address=hex(game), size=length,
                                 offset=offset, rva=address + index))
        return rows


def checksum(data, field):
    value = 0
    for offset in range(0, len(data), 2):
        word = int.from_bytes(data[offset:offset+2], "little")
        if field <= offset < field + 4:
            word = 0
        value += word
        value = (value & 0xFFFF) + (value >> 16)
    value = (value & 0xFFFF) + (value >> 16)
    return value + len(data)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dll", type=Path, default=Path("CnCNet-Spawner-NP2.dll"))
    parser.add_argument("--evidence", type=Path, default=Path("docs/RE/1117"))
    args = parser.parse_args()
    original = args.dll.read_bytes()
    if digest(original) != EXPECTED_SHA256:
        raise SystemExit("Input is not the audited original DLL; no changes made.")
    inventory = json.loads((args.evidence / "obfuscated_hooks_inventory.json").read_text())
    expected = {(r["name"], r["address"], r["size"])
                for r in inventory["obfuscated_declarations"]}
    pe = PE(original)
    rows = pe.hooks()
    removed = [r for r in rows if (r["name"], r["address"], r["size"]) in expected]
    assert len(rows) == 164 and len(removed) == len(expected) == 15
    kept = [r for r in rows if r not in removed]
    patched = bytearray(original)
    for row in removed:
        patched[row["offset"]:row["offset"]+16] = bytes(16)

    # A zeroed name pointer must not acquire the image-base delta on relocation.
    reloc_rva = pe.u32(pe.optional + 96 + 5*8)
    reloc_size = pe.u32(pe.optional + 100 + 5*8)
    cursor = pe.offset(reloc_rva)
    end = cursor + reloc_size
    removed_relocations = []
    while cursor < end:
        page, size = struct.unpack_from("<II", original, cursor)
        assert size >= 8 and size % 2 == 0 and cursor + size <= end
        for entry in range(cursor + 8, cursor + size, 2):
            word = pe.u16(entry)
            kind, target = word >> 12, page + (word & 0xFFF)
            if kind and any(r["rva"] <= target < r["rva"]+16 for r in removed):
                assert kind == 3
                struct.pack_into("<H", patched, entry, 0)  # IMAGE_REL_BASED_ABSOLUTE
                removed_relocations.append(dict(entry_offset=entry, target_rva=hex(target)))
        cursor += size
    assert len(removed_relocations) == 15
    field = pe.optional + 64
    struct.pack_into("<I", patched, field, checksum(patched, field))
    after = PE(patched)
    assert after.hooks() == kept
    assert len(after.hooks()) == 149
    assert len(patched) == len(original)
    allowed = set(range(field, field+4))
    for row in removed:
        allowed.update(range(row["offset"], row["offset"]+16))
    for relocation in removed_relocations:
        allowed.update(range(relocation["entry_offset"], relocation["entry_offset"]+2))
    changed = [i for i, (a, b) in enumerate(zip(original, patched)) if a != b]
    assert set(changed) <= allowed
    args.evidence.mkdir(parents=True, exist_ok=True)
    backup = args.evidence / "CnCNet-Spawner-NP2.original-a0c23ecf.dll.bak"
    if backup.exists():
        assert backup.read_bytes() == original
    else:
        with backup.open("xb") as stream:
            stream.write(original)
    report = dict(original_sha256=digest(original), patched_sha256=digest(patched),
                  backup=str(backup), removed_hook_count=15, remaining_hook_count=149,
                  removed_registrations=removed, removed_relocations=removed_relocations,
                  changed_byte_count=len(changed), modified_offsets=changed,
                  scope="Only audited registrations and their relocations; function bodies and dynamic patches remain.",
                  runtime_tested=False)
    output = args.dll.with_name(args.dll.name + ".patched.tmp")
    with output.open("xb") as stream:
        stream.write(patched)
    assert PE(output.read_bytes()).hooks() == kept
    output.replace(args.dll)
    (args.evidence / "obfuscated_hooks_removal_report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n")
    print(json.dumps({k: report[k] for k in
                     ("original_sha256", "patched_sha256", "backup",
                      "removed_hook_count", "remaining_hook_count", "changed_byte_count")}, indent=2))


if __name__ == "__main__":
    main()
