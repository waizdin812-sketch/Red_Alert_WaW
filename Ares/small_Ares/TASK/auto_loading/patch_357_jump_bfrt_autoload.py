from __future__ import print_function

import hashlib
import importlib.util
import os
import struct


ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
SOURCE = os.path.join(ROOT, "gamemd_357_jump.exe")
OUTPUT = os.environ.get(
    "BFRT_357_OUTPUT", os.path.join(ROOT, "gamemd_357_jump_bfrt.exe"))
EXPECTED_SOURCE_SHA256 = "d33a5271b0b79ef6b3ff8160458e23e9a4346e075811970695497c12700c4e8f"
EXPECTED_TIMESTAMP = 0x3BDF544E
EXPECTED_HOOK = bytes.fromhex("E8 50 EB FC FF")
SECTION_NAME = b".bfrt\0\0\0"
SECTION_CHARACTERISTICS = 0xE0000020  # code, execute, read, write
HOOK_VA = 0x004FB64B


COMMON_PATH = os.path.join(os.path.dirname(__file__), "patch_bfrt_autoload.py")
spec = importlib.util.spec_from_file_location("bfrt_common", COMMON_PATH)
common = importlib.util.module_from_spec(spec)
spec.loader.exec_module(common)


def main():
    with open(SOURCE, "rb") as source_file:
        original = source_file.read()
    source_hash = hashlib.sha256(original).hexdigest()
    if source_hash != EXPECTED_SOURCE_SHA256:
        raise ValueError("unexpected gamemd_357_jump.exe SHA-256: " + source_hash)
    data = bytearray(original)

    pe_offset = common.u32(data, 0x3C)
    if data[pe_offset:pe_offset + 4] != b"PE\0\0":
        raise ValueError("invalid PE signature")
    file_header = pe_offset + 4
    section_count = common.u16(data, file_header + 2)
    if common.u32(data, file_header + 4) != EXPECTED_TIMESTAMP:
        raise ValueError("unexpected PE timestamp")
    optional_size = common.u16(data, file_header + 16)
    optional = file_header + 20
    if common.u16(data, optional) != 0x10B:
        raise ValueError("input is not PE32")

    image_base = common.u32(data, optional + 28)
    section_alignment = common.u32(data, optional + 32)
    file_alignment = common.u32(data, optional + 36)
    section_table = optional + optional_size
    new_header = section_table + section_count * 40
    first_raw = min(common.u32(data, section_table + i * 40 + 20)
                    for i in range(section_count))
    if new_header + 40 > first_raw:
        raise ValueError("PE headers have no room for .bfrt")
    if any(data[new_header:new_header + 40]):
        raise ValueError("new section-header area is not empty")

    last_virtual_end = 0
    last_raw_end = 0
    for index in range(section_count):
        header = section_table + index * 40
        if bytes(data[header:header + 8]) == SECTION_NAME:
            raise ValueError("input already contains .bfrt")
        virtual_size = common.u32(data, header + 8)
        virtual_address = common.u32(data, header + 12)
        raw_size = common.u32(data, header + 16)
        raw_offset = common.u32(data, header + 20)
        last_virtual_end = max(last_virtual_end,
                               virtual_address + max(virtual_size, raw_size))
        last_raw_end = max(last_raw_end, raw_offset + raw_size)
    if last_raw_end != len(data):
        raise ValueError("input has overlay data; refusing to move it")

    hook_offset = common.rva_to_offset(
        data, section_table, section_count, HOOK_VA - image_base)
    actual_hook = bytes(data[hook_offset:hook_offset + len(EXPECTED_HOOK)])
    if actual_hook != EXPECTED_HOOK:
        raise ValueError("unexpected 0x4FB64B bytes: " + actual_hook.hex(" "))

    new_rva = common.align(last_virtual_end, section_alignment)
    new_raw = common.align(last_raw_end, file_alignment)
    new_va = image_base + new_rva
    stub = common.build_stub(new_va)
    virtual_size = len(stub)
    raw_size = common.align(virtual_size, file_alignment)
    if new_raw > len(data):
        data.extend(b"\0" * (new_raw - len(data)))
    data.extend(stub)
    data.extend(b"\0" * (raw_size - len(stub)))

    struct.pack_into("<8sIIIIIIHHI", data, new_header,
                     SECTION_NAME, virtual_size, new_rva, raw_size, new_raw,
                     0, 0, 0, 0, SECTION_CHARACTERISTICS)
    struct.pack_into("<H", data, file_header + 2, section_count + 1)
    struct.pack_into("<I", data, optional + 56,
                     common.align(new_rva + virtual_size, section_alignment))
    data[hook_offset:hook_offset + 5] = (
        b"\xE9" + struct.pack("<i", new_va - (HOOK_VA + 5)))

    checksum_offset = optional + 64
    struct.pack_into("<I", data, checksum_offset, 0)
    struct.pack_into("<I", data, checksum_offset,
                     common.pe_checksum(bytes(data), checksum_offset))
    with open(OUTPUT, "wb") as output_file:
        output_file.write(data)

    print("source sha256:", source_hash)
    print("output sha256:", hashlib.sha256(data).hexdigest())
    print("BFRT hook: 0x%08X -> 0x%08X" % (HOOK_VA, new_va))
    print("stub size: %d; section raw size: 0x%X" %
          (virtual_size, raw_size))
    print("created:", OUTPUT)


if __name__ == "__main__":
    main()