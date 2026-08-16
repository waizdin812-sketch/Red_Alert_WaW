from __future__ import print_function

import hashlib
import importlib.util
import os
import struct

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", ".."))
SOURCE = os.path.join(ROOT, "gamemd_357_jump.exe")
OUTPUT = os.environ.get(
    "INI_AUTOLOAD_OUTPUT", os.path.join(ROOT, "gamemd_357_jump_autoload_ini.exe"))
EXPECTED_SOURCE_SHA256 = "d33a5271b0b79ef6b3ff8160458e23e9a4346e075811970695497c12700c4e8f"
EXPECTED_TIMESTAMP = 0x3BDF544E
EXPECTED_HOOK = bytes.fromhex("E8 50 EB FC FF")
SECTION_NAME = b".aloini\0"
SECTION_CHARACTERISTICS = 0xE0000020
HOOK_VA = 0x004FB64B

COMMON_PATH = os.path.join(os.path.dirname(__file__), "patch_bfrt_autoload.py")
spec = importlib.util.spec_from_file_location("autoload_ini_common", COMMON_PATH)
common = importlib.util.module_from_spec(spec)
spec.loader.exec_module(common)


def build_fixed_test_stub(stub_va):
    """Build the proven BFRT/E1 path without reading any INI values."""
    x = common.X86(stub_va)
    x.emit(b"\x8B\xCB")
    x.call(common.COMPLETED_PRODUCTION_VA)
    x.emit(b"\x9C\x60\x83\xEC\x18")
    x.emit(b"\x85\xF6")
    x.branch(b"\x0F\x84", "done")
    x.emit(b"\x89\x74\x24\x0C")

    # GetTechnoType and require BFRT.
    x.emit(b"\x8B\x06\x8B\xCE\xFF\x90\x84\x00\x00\x00\x85\xC0")
    x.branch(b"\x0F\x84", "done")
    x.emit(b"\x89\x44\x24\x14")
    x.emit(b"\x81\x78\x24BFRT")
    x.branch(b"\x0F\x85", "done")
    x.emit(b"\x80\x78\x28\x00")
    x.branch(b"\x0F\x85", "done")

    # Owner is the argument to InfantryTypeClass::CreateObject.
    x.emit(b"\x8B\x74\x24\x0C\x8B\x86" + struct.pack("<I", common.OWNER_OFFSET))
    x.emit(b"\x85\xC0")
    x.branch(b"\x0F\x84", "done")
    x.emit(b"\x89\x44\x24\x10")

    # Find E1 in the global infantry type vector.
    x.emit(b"\x8B\x1D" + struct.pack("<I", common.INFANTRY_TYPE_ARRAY_VA + 4))
    x.emit(b"\x8B\x0D" + struct.pack("<I", common.INFANTRY_TYPE_ARRAY_VA + 0x10))
    x.emit(b"\x85\xDB")
    x.branch(b"\x0F\x84", "done")
    x.emit(b"\x85\xC9")
    x.branch(b"\x0F\x8E", "done")
    x.emit(b"\x31\xD2")
    x.label("find_e1")
    x.emit(b"\x8B\x04\x93\x85\xC0")
    x.branch(b"\x0F\x84", "next_e1")
    x.emit(b"\x66\x81\x78\x24E1")
    x.branch(b"\x0F\x85", "next_e1")
    x.emit(b"\x80\x78\x26\x00")
    x.branch(b"\x0F\x84", "found_e1")
    x.label("next_e1")
    x.emit(b"\x42\x39\xC8")
    x.branch(b"\x0F\x8C", "find_e1")
    x.branch(b"\xE9", "done")

    x.label("found_e1")
    x.emit(b"\x89\x44\x24\x08")
    x.label("create_loop")
    # ESI is reused as the transport pointer by native calls below. Mirror the
    # proven payload and stop from the transport's passenger count instead of
    # using ESI as a loop counter.
    x.emit(b"\x8B\x74\x24\x0C")
    x.emit(b"\x83\xBE" + struct.pack("<I", common.PASSENGERS_OFFSET) + b"\x04")
    x.branch(b"\x0F\x8D", "done")
    x.emit(b"\x8B\x6C\x24\x08\x8B\x45\x00\x8B\xCD")
    x.emit(b"\xFF\x74\x24\x10\xFF\x90" + struct.pack("<I", common.CREATE_OBJECT_SLOT))
    x.emit(b"\x85\xC0")
    x.branch(b"\x0F\x84", "done")
    x.emit(b"\x89\x04\x24")
    x.emit(b"\x8B\x10\x8B\xC8")
    x.emit(b"\x8B\x74\x24\x0C\x8D\x86" + struct.pack("<I", common.LOCATION_OFFSET) + b"\x50")
    x.emit(b"\xFF\x92" + struct.pack("<I", common.SET_LOCATION_SLOT))
    x.emit(b"\x8B\x04\x24\x8B\x10\x8B\xC8")
    x.emit(b"\xFF\x92" + struct.pack("<I", common.REMOVE_SLOT))
    x.emit(b"\x8B\x7C\x24\x14\x80\xBF" + struct.pack("<I", common.OPEN_TOPPED_OFFSET) + b"\x00")
    x.branch(b"\x0F\x84", "not_open_topped")
    x.emit(b"\x8B\x74\x24\x0C\xFF\x34\x24\x8B\xCE")
    x.call(common.ENTERED_OPEN_TOPPED_VA)
    x.label("not_open_topped")
    x.emit(b"\x8B\x74\x24\x0C\x8B\x04\x24")
    x.emit(b"\x89\xB0" + struct.pack("<I", common.TRANSPORTER_OFFSET))
    x.emit(b"\x50\x8D\x8E" + struct.pack("<I", common.PASSENGERS_OFFSET))
    x.call(common.PASSENGERS_ADD_VA)
    x.branch(b"\xE9", "create_loop")

    x.label("done")
    x.emit(b"\x83\xC4\x18\x61\x9D")
    x.jump(common.HOOK_RETURN_VA)
    stub, unused_labels = x.finish()
    return stub


def verify_output(original, output, info):
    pe_offset = common.u32(output, 0x3C)
    file_header = pe_offset + 4
    optional = file_header + 20
    section_table = optional + common.u16(output, file_header + 16)
    if common.u16(output, file_header + 2) != info["old_sections"] + 1:
        raise ValueError("output section count validation failed")
    header = section_table + info["old_sections"] * 40
    expected = (SECTION_NAME, info["stub_size"], info["new_rva"],
                info["raw_size"], info["new_raw"], SECTION_CHARACTERISTICS)
    actual = (bytes(output[header:header + 8]), common.u32(output, header + 8),
              common.u32(output, header + 12), common.u32(output, header + 16),
              common.u32(output, header + 20), common.u32(output, header + 36))
    if actual != expected:
        raise ValueError("output .aloini header validation failed")

    hook = bytes(output[info["hook_offset"]:info["hook_offset"] + 5])
    if hook[0] != 0xE9:
        raise ValueError("output hook is not a near JMP")
    if HOOK_VA + 5 + struct.unpack_from("<i", hook, 1)[0] != info["new_va"]:
        raise ValueError("output hook target validation failed")
    stub = bytes(output[info["new_raw"]:info["new_raw"] + info["stub_size"]])
    if stub != info["stub"] or b"BFRT" not in stub or b"E1" not in stub:
        raise ValueError("output fixed BFRT/E1 payload validation failed")
    for target in (common.COMPLETED_PRODUCTION_VA,
                   common.ENTERED_OPEN_TOPPED_VA, common.PASSENGERS_ADD_VA):
        if not any(stub[index] == 0xE8 and
                   info["new_va"] + index + 5 + struct.unpack_from("<i", stub, index + 1)[0] == target
                   for index in range(len(stub) - 4)):
            raise ValueError("required payload call missing: 0x%08X" % target)
    if b"AutoLoad\0" in stub or b"AutoLoadInf\0" in stub:
        raise ValueError("fixed test payload unexpectedly contains INI keys")

    stored_checksum = common.u32(output, optional + 64)
    check_data = bytearray(output)
    struct.pack_into("<I", check_data, optional + 64, 0)
    if stored_checksum != common.pe_checksum(bytes(check_data), optional + 64):
        raise ValueError("output PE checksum validation failed")

    allowed = [(file_header + 2, file_header + 4),
               (optional + 56, optional + 60),
               (optional + 64, optional + 68),
               (header, header + 40),
               (info["hook_offset"], info["hook_offset"] + 5)]
    for offset, (before, after) in enumerate(zip(original, output[:len(original)])):
        if before != after and not any(start <= offset < end for start, end in allowed):
            raise ValueError("unexpected original-file modification at 0x%X" % offset)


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
    if new_header + 40 > first_raw or any(data[new_header:new_header + 40]):
        raise ValueError("PE headers have no empty slot for .aloini")

    last_virtual_end = 0
    last_raw_end = 0
    for index in range(section_count):
        header = section_table + index * 40
        if bytes(data[header:header + 8]) == SECTION_NAME:
            raise ValueError("input already contains .aloini")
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
    if bytes(data[hook_offset:hook_offset + 5]) != EXPECTED_HOOK:
        raise ValueError("unexpected production-hook bytes")

    new_rva = common.align(last_virtual_end, section_alignment)
    new_raw = common.align(last_raw_end, file_alignment)
    new_va = image_base + new_rva
    stub = build_fixed_test_stub(new_va)
    labels = {}
    virtual_size = len(stub)
    raw_size = common.align(virtual_size, file_alignment)
    if virtual_size > 0x1000:
        raise ValueError("INI payload unexpectedly exceeds one page")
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

    info = {"old_sections": section_count, "new_rva": new_rva,
            "new_raw": new_raw, "new_va": new_va, "raw_size": raw_size,
            "stub_size": virtual_size, "hook_offset": hook_offset, "stub": stub}
    verify_output(original, bytes(data), info)
    with open(OUTPUT, "wb") as output_file:
        output_file.write(data)
    with open(OUTPUT, "rb") as output_file:
        verify_output(original, output_file.read(), info)
    print("source sha256:", source_hash)
    print("output sha256:", hashlib.sha256(data).hexdigest())
    print("INI autoload hook: 0x%08X -> 0x%08X" % (HOOK_VA, new_va))
    print("stub size: %d (0x%X); section raw size: 0x%X" %
          (virtual_size, virtual_size, raw_size))
    print("mode: fixed BFRT with four E1 passengers; INI is ignored")
    print("created:", OUTPUT)


if __name__ == "__main__":
    main()