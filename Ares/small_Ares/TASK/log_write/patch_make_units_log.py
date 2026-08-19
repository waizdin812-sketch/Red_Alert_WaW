from __future__ import print_function

import hashlib
import os
import struct


ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", ".."))
SOURCE = os.path.join(ROOT, "gamemd_357_jump.exe")
OUTPUT = os.environ.get(
    "MAKE_UNITS_LOG_OUTPUT", os.path.join(ROOT, "gamemd_357_jump_make_units_log.exe"))

EXPECTED_SOURCE_SHA256 = "d33a5271b0b79ef6b3ff8160458e23e9a4346e075811970695497c12700c4e8f"
EXPECTED_TIMESTAMP = 0x3BDF544E
EXPECTED_HOOK = bytes.fromhex("E8 50 EB FC FF")
HOOK_VA = 0x004FB64B
HOOK_RETURN_VA = 0x004FB650
COMPLETED_PRODUCTION_VA = 0x004CA1A0

SECTION_NAME = b".mklog\0\0"
SECTION_CHARACTERISTICS = 0xE0000020

# These addresses are IAT slots in the exact source executable above.
CREATE_FILE_A_IAT = 0x007E11BC
WRITE_FILE_IAT = 0x007E11A0
SET_FILE_POINTER_IAT = 0x007E11C0
CLOSE_HANDLE_IAT = 0x007E11E0

LOG_FILE_NAME = b"make_units.log\0"
LOG_LINE = b"make units!!!!\r\n"


def u16(data, offset):
    return struct.unpack_from("<H", data, offset)[0]


def u32(data, offset):
    return struct.unpack_from("<I", data, offset)[0]


def align(value, alignment):
    return (value + alignment - 1) & ~(alignment - 1)


def rva_to_offset(data, section_table, section_count, rva):
    for index in range(section_count):
        header = section_table + index * 40
        virtual_size = u32(data, header + 8)
        virtual_address = u32(data, header + 12)
        raw_size = u32(data, header + 16)
        raw_offset = u32(data, header + 20)
        if virtual_address <= rva < virtual_address + max(virtual_size, raw_size):
            return raw_offset + rva - virtual_address
    raise ValueError("RVA 0x%08X is not mapped" % rva)


def pe_checksum(data, checksum_offset):
    checksum = 0
    padded = data + b"\0" * ((4 - len(data) % 4) % 4)
    for offset in range(0, len(padded), 4):
        value = 0 if offset == checksum_offset else u32(padded, offset)
        checksum = (checksum & 0xFFFFFFFF) + value + (checksum >> 32)
        checksum = (checksum & 0xFFFFFFFF) + (checksum >> 32)
    checksum = (checksum & 0xFFFF) + (checksum >> 16)
    checksum += checksum >> 16
    return (checksum & 0xFFFF) + len(data)


class X86(object):
    def __init__(self, base_va):
        self.base_va = base_va
        self.code = bytearray()
        self.labels = {}
        self.rel32 = []
        self.abs32 = []

    def emit(self, value):
        self.code.extend(value)

    def label(self, name):
        if name in self.labels:
            raise ValueError("duplicate label: " + name)
        self.labels[name] = len(self.code)

    def branch(self, opcode, label):
        self.emit(opcode)
        self.rel32.append((len(self.code), label))
        self.emit(b"\0\0\0\0")

    def address(self, label):
        self.abs32.append((len(self.code), label))
        self.emit(b"\0\0\0\0")

    def call(self, va):
        next_va = self.base_va + len(self.code) + 5
        self.emit(b"\xE8" + struct.pack("<i", va - next_va))

    def call_iat(self, va):
        self.emit(b"\xFF\x15" + struct.pack("<I", va))

    def jump(self, va):
        next_va = self.base_va + len(self.code) + 5
        self.emit(b"\xE9" + struct.pack("<i", va - next_va))

    def finish(self):
        for offset, name in self.rel32:
            if name not in self.labels:
                raise ValueError("undefined label: " + name)
            struct.pack_into("<i", self.code, offset,
                             self.labels[name] - (offset + 4))
        for offset, name in self.abs32:
            if name not in self.labels:
                raise ValueError("undefined label: " + name)
            struct.pack_into("<I", self.code, offset,
                             self.base_va + self.labels[name])
        return bytes(self.code)


def build_stub(stub_va):
    x = X86(stub_va)

    # Preserve the hook-entry state while writing the diagnostic line.
    x.emit(b"\x9C\x60")

    # CreateFileA("make_units.log", GENERIC_WRITE, 0, NULL, OPEN_ALWAYS,
    #             FILE_ATTRIBUTE_NORMAL, NULL)
    x.emit(b"\x6A\x00")
    x.emit(b"\x68\x80\x00\x00\x00")
    x.emit(b"\x6A\x04")
    x.emit(b"\x6A\x00")
    x.emit(b"\x6A\x00")
    x.emit(b"\x68\x00\x00\x00\x40")
    x.emit(b"\x68")
    x.address("log_file_name")
    x.call_iat(CREATE_FILE_A_IAT)
    x.emit(b"\x83\xF8\xFF")
    x.branch(b"\x0F\x84", "restore_state")
    x.emit(b"\x89\xC3")

    # Seek to EOF so each production event appends one independent line.
    x.emit(b"\x6A\x02\x6A\x00\x6A\x00\x53")
    x.call_iat(SET_FILE_POINTER_IAT)

    # WriteFile(handle, "make units!!!!\\r\\n", 16, &written, NULL)
    x.emit(b"\x83\xEC\x04")
    x.emit(b"\x6A\x00")
    x.emit(b"\x8D\x44\x24\x04\x50")
    x.emit(b"\x6A" + bytes((len(LOG_LINE),)))
    x.emit(b"\x68")
    x.address("log_line")
    x.emit(b"\x53")
    x.call_iat(WRITE_FILE_IAT)
    x.emit(b"\x83\xC4\x04")

    x.emit(b"\x53")
    x.call_iat(CLOSE_HANDLE_IAT)

    x.label("restore_state")
    x.emit(b"\x61\x9D")

    # Replay the overwritten call exactly once and continue after it.
    x.emit(b"\x8B\xCB")
    x.call(COMPLETED_PRODUCTION_VA)
    x.jump(HOOK_RETURN_VA)

    x.label("log_file_name")
    x.emit(LOG_FILE_NAME)
    x.label("log_line")
    x.emit(LOG_LINE)
    return x.finish()


def has_direct_call(stub, stub_va, target):
    return any(stub[offset] == 0xE8 and
               stub_va + offset + 5 + struct.unpack_from("<i", stub, offset + 1)[0] == target
               for offset in range(len(stub) - 4))


def verify_output(original, output, info):
    pe_offset = u32(output, 0x3C)
    file_header = pe_offset + 4
    optional = file_header + 20
    section_table = optional + u16(output, file_header + 16)
    if u16(output, file_header + 2) != info["old_sections"] + 1:
        raise ValueError("output section count validation failed")

    header = section_table + info["old_sections"] * 40
    actual_header = (bytes(output[header:header + 8]), u32(output, header + 8),
                     u32(output, header + 12), u32(output, header + 16),
                     u32(output, header + 20), u32(output, header + 36))
    expected_header = (SECTION_NAME, info["stub_size"], info["new_rva"],
                       info["raw_size"], info["new_raw"], SECTION_CHARACTERISTICS)
    if actual_header != expected_header:
        raise ValueError("output .mklog header validation failed")

    hook = bytes(output[info["hook_offset"]:info["hook_offset"] + 5])
    if hook[0] != 0xE9 or HOOK_VA + 5 + struct.unpack_from("<i", hook, 1)[0] != info["new_va"]:
        raise ValueError("output hook target validation failed")

    stub = bytes(output[info["new_raw"]:info["new_raw"] + info["stub_size"]])
    if stub != info["stub"]:
        raise ValueError("output payload validation failed")
    if LOG_FILE_NAME not in stub or LOG_LINE not in stub:
        raise ValueError("output log strings are missing")
    if not has_direct_call(stub, info["new_va"], COMPLETED_PRODUCTION_VA):
        raise ValueError("output does not replay CompletedProduction")
    for iat in (CREATE_FILE_A_IAT, WRITE_FILE_IAT, SET_FILE_POINTER_IAT, CLOSE_HANDLE_IAT):
        if b"\xFF\x15" + struct.pack("<I", iat) not in stub:
            raise ValueError("output IAT call missing: 0x%08X" % iat)

    checksum_offset = optional + 64
    stored_checksum = u32(output, checksum_offset)
    checksum_data = bytearray(output)
    struct.pack_into("<I", checksum_data, checksum_offset, 0)
    if stored_checksum != pe_checksum(bytes(checksum_data), checksum_offset):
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
        raise ValueError("unexpected source SHA-256: " + source_hash)

    data = bytearray(original)
    pe_offset = u32(data, 0x3C)
    if data[pe_offset:pe_offset + 4] != b"PE\0\0":
        raise ValueError("invalid PE signature")
    file_header = pe_offset + 4
    section_count = u16(data, file_header + 2)
    if u32(data, file_header + 4) != EXPECTED_TIMESTAMP:
        raise ValueError("unexpected PE timestamp")
    optional = file_header + 20
    optional_size = u16(data, file_header + 16)
    if u16(data, optional) != 0x10B:
        raise ValueError("input is not PE32")
    image_base = u32(data, optional + 28)
    section_alignment = u32(data, optional + 32)
    file_alignment = u32(data, optional + 36)
    section_table = optional + optional_size
    new_header = section_table + section_count * 40
    first_raw = min(u32(data, section_table + index * 40 + 20)
                    for index in range(section_count))
    if new_header + 40 > first_raw or any(data[new_header:new_header + 40]):
        raise ValueError("PE headers have no empty slot for .mklog")

    last_virtual_end = 0
    last_raw_end = 0
    for index in range(section_count):
        header = section_table + index * 40
        if bytes(data[header:header + 8]) == SECTION_NAME:
            raise ValueError("input already contains .mklog")
        virtual_size = u32(data, header + 8)
        virtual_address = u32(data, header + 12)
        raw_size = u32(data, header + 16)
        raw_offset = u32(data, header + 20)
        last_virtual_end = max(last_virtual_end, virtual_address + max(virtual_size, raw_size))
        last_raw_end = max(last_raw_end, raw_offset + raw_size)
    if last_raw_end != len(data):
        raise ValueError("input has overlay data; refusing to move it")

    hook_offset = rva_to_offset(data, section_table, section_count, HOOK_VA - image_base)
    if bytes(data[hook_offset:hook_offset + 5]) != EXPECTED_HOOK:
        raise ValueError("unexpected production-hook bytes")

    new_rva = align(last_virtual_end, section_alignment)
    new_raw = align(last_raw_end, file_alignment)
    new_va = image_base + new_rva
    stub = build_stub(new_va)
    raw_size = align(len(stub), file_alignment)
    if new_raw > len(data):
        data.extend(b"\0" * (new_raw - len(data)))
    data.extend(stub)
    data.extend(b"\0" * (raw_size - len(stub)))

    struct.pack_into("<8sIIIIIIHHI", data, new_header,
                     SECTION_NAME, len(stub), new_rva, raw_size, new_raw,
                     0, 0, 0, 0, SECTION_CHARACTERISTICS)
    struct.pack_into("<H", data, file_header + 2, section_count + 1)
    struct.pack_into("<I", data, optional + 56, align(new_rva + len(stub), section_alignment))
    data[hook_offset:hook_offset + 5] = b"\xE9" + struct.pack("<i", new_va - (HOOK_VA + 5))
    checksum_offset = optional + 64
    struct.pack_into("<I", data, checksum_offset, 0)
    struct.pack_into("<I", data, checksum_offset, pe_checksum(bytes(data), checksum_offset))

    info = {"old_sections": section_count, "new_rva": new_rva, "new_raw": new_raw,
            "new_va": new_va, "raw_size": raw_size, "stub_size": len(stub),
            "hook_offset": hook_offset, "stub": stub}
    verify_output(original, bytes(data), info)
    with open(OUTPUT, "wb") as output_file:
        output_file.write(data)
    with open(OUTPUT, "rb") as output_file:
        verify_output(original, output_file.read(), info)

    print("source sha256:", source_hash)
    print("output sha256:", hashlib.sha256(data).hexdigest())
    print("production hook: 0x%08X -> 0x%08X" % (HOOK_VA, new_va))
    print("stub size: %d (0x%X); section raw size: 0x%X" % (len(stub), len(stub), raw_size))
    print("log file: make_units.log")
    print("created:", OUTPUT)


if __name__ == "__main__":
    main()
