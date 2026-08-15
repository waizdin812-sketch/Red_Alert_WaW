from __future__ import print_function

import hashlib
import os
import struct


ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
SOURCE = os.path.join(ROOT, "gamemd.exe")
OUTPUT = os.path.join(ROOT, "gamemd_initmoney.exe")

EXPECTED_TIMESTAMP = 0x3BDF544E
HOOK_VA = 0x0055AFB3
HOOK_RETURN_VA = 0x0055AFB9
PLAYER_POINTER_VA = 0x00A83D4C
CURRENT_FRAME_VA = 0x00A8ED84
EXPECTED_HOOK = bytes.fromhex("8B 15 40 CD AB 00")
SECTION_NAME = b".imny\0\0\0"
SECTION_CHARACTERISTICS = 0xE0000020  # code, execute, read, write


def align(value, alignment):
    return (value + alignment - 1) & ~(alignment - 1)


def u16(data, offset):
    return struct.unpack_from("<H", data, offset)[0]


def u32(data, offset):
    return struct.unpack_from("<I", data, offset)[0]


def rva_to_offset(data, section_table, section_count, rva):
    for index in range(section_count):
        header = section_table + index * 40
        virtual_size = u32(data, header + 8)
        virtual_address = u32(data, header + 12)
        raw_size = u32(data, header + 16)
        raw_offset = u32(data, header + 20)
        mapped_size = max(virtual_size, raw_size)
        if virtual_address <= rva < virtual_address + mapped_size:
            return raw_offset + rva - virtual_address
    raise ValueError("RVA 0x%08X is not mapped by any section" % rva)


def pe_checksum(data, checksum_offset):
    checksum = 0
    padded = data + b"\0" * ((4 - len(data) % 4) % 4)
    for offset in range(0, len(padded), 4):
        value = 0 if offset == checksum_offset else u32(padded, offset)
        checksum = (checksum & 0xFFFFFFFF) + value + (checksum >> 32)
        checksum = (checksum & 0xFFFFFFFF) + (checksum >> 32)
    checksum = (checksum & 0xFFFF) + (checksum >> 16)
    checksum = checksum + (checksum >> 16)
    return (checksum & 0xFFFF) + len(data)


def main():
    with open(SOURCE, "rb") as source_file:
        original = source_file.read()
    data = bytearray(original)

    pe_offset = u32(data, 0x3C)
    if data[pe_offset:pe_offset + 4] != b"PE\0\0":
        raise ValueError("gamemd.exe has no valid PE signature")

    file_header = pe_offset + 4
    section_count = u16(data, file_header + 2)
    timestamp = u32(data, file_header + 4)
    optional_size = u16(data, file_header + 16)
    optional = file_header + 20
    if u16(data, optional) != 0x10B:
        raise ValueError("gamemd.exe is not a PE32 executable")
    if timestamp != EXPECTED_TIMESTAMP:
        raise ValueError("unexpected PE timestamp 0x%08X" % timestamp)

    image_base = u32(data, optional + 28)
    section_alignment = u32(data, optional + 32)
    file_alignment = u32(data, optional + 36)
    section_table = optional + optional_size
    new_header = section_table + section_count * 40
    first_raw = min(u32(data, section_table + index * 40 + 20)
                    for index in range(section_count))
    if new_header + 40 > first_raw:
        raise ValueError("PE headers have no room for another section")
    if any(data[new_header:new_header + 40]):
        raise ValueError("new section-header area is not empty")

    for index in range(section_count):
        header = section_table + index * 40
        if bytes(data[header:header + 8]) == SECTION_NAME:
            raise ValueError("gamemd.exe already contains the initmoney section")

    hook_rva = HOOK_VA - image_base
    hook_offset = rva_to_offset(data, section_table, section_count, hook_rva)
    actual_hook = bytes(data[hook_offset:hook_offset + len(EXPECTED_HOOK)])
    if actual_hook != EXPECTED_HOOK:
        raise ValueError("unexpected bytes at 0x%08X: %s" %
                         (HOOK_VA, actual_hook.hex(" ")))

    last_virtual_end = 0
    last_raw_end = 0
    for index in range(section_count):
        header = section_table + index * 40
        virtual_size = u32(data, header + 8)
        virtual_address = u32(data, header + 12)
        raw_size = u32(data, header + 16)
        raw_offset = u32(data, header + 20)
        last_virtual_end = max(last_virtual_end,
                               virtual_address + max(virtual_size, raw_size))
        last_raw_end = max(last_raw_end, raw_offset + raw_size)
    if last_raw_end != len(data):
        raise ValueError("gamemd.exe contains overlay data; refusing to move it")

    new_rva = align(last_virtual_end, section_alignment)
    new_raw = align(last_raw_end, file_alignment)
    new_va = image_base + new_rva

    # Preserve all state changed by the patch. The byte after the code is an
    # in-image "armed" flag: nonzero frames re-arm it, and frame zero consumes
    # it only after HouseClass::Player is valid. This applies once per new game
    # while leaving saves that resume at a nonzero frame unchanged.
    stub = bytearray()
    fixups = []
    labels = {}

    def label(name):
        labels[name] = len(stub)

    def short_jump(opcode, target):
        stub.append(opcode)
        fixups.append((len(stub), target))
        stub.append(0)

    stub += b"\x9C\x50"                              # pushfd; push eax
    stub += b"\xA1" + struct.pack("<I", CURRENT_FRAME_VA)
    stub += b"\x85\xC0"                              # test eax,eax
    short_jump(0x74, "frame_zero")                     # jz frame_zero
    stub += b"\xC6\x05"                              # mov byte ptr [armed],1
    armed_address_fixup_1 = len(stub)
    stub += b"\0\0\0\0\x01"
    short_jump(0xEB, "restore")                        # jmp restore

    label("frame_zero")
    stub += b"\x80\x3D"                              # cmp byte ptr [armed],0
    armed_address_fixup_2 = len(stub)
    stub += b"\0\0\0\0\x00"
    short_jump(0x74, "restore")                        # je restore
    stub += b"\xA1" + struct.pack("<I", PLAYER_POINTER_VA)
    stub += b"\x85\xC0"                              # test eax,eax
    short_jump(0x74, "restore")                        # jz restore
    stub += b"\xC7\x80\x0C\x03\x00\x00"      # mov [eax+30C],10
    stub += struct.pack("<I", 10)
    stub += b"\xC6\x05"                              # mov byte ptr [armed],0
    armed_address_fixup_3 = len(stub)
    stub += b"\0\0\0\0\x00"

    label("restore")
    stub += b"\x58\x9D"                              # pop eax; popfd
    stub += EXPECTED_HOOK                               # replay mov edx,[...]
    jump_back_from = new_va + len(stub) + 5
    stub += b"\xE9" + struct.pack("<i", HOOK_RETURN_VA - jump_back_from)

    armed_offset = len(stub)
    armed_va = new_va + armed_offset
    stub.append(1)

    for displacement_offset, target in fixups:
        displacement = labels[target] - (displacement_offset + 1)
        if not -128 <= displacement <= 127:
            raise ValueError("short jump to %s is out of range" % target)
        struct.pack_into("<b", stub, displacement_offset, displacement)
    for fixup in (armed_address_fixup_1, armed_address_fixup_2,
                  armed_address_fixup_3):
        struct.pack_into("<I", stub, fixup, armed_va)

    raw_size = align(len(stub), file_alignment)
    virtual_size = len(stub)
    if new_raw > len(data):
        data.extend(b"\0" * (new_raw - len(data)))
    data.extend(stub)
    data.extend(b"\0" * (raw_size - len(stub)))

    struct.pack_into("<8sIIIIIIHHI", data, new_header,
                     SECTION_NAME, virtual_size, new_rva, raw_size, new_raw,
                     0, 0, 0, 0, SECTION_CHARACTERISTICS)
    struct.pack_into("<H", data, file_header + 2, section_count + 1)
    struct.pack_into("<I", data, optional + 56,
                     align(new_rva + virtual_size, section_alignment))

    hook_jump = b"\xE9" + struct.pack("<i", new_va - (HOOK_VA + 5)) + b"\x90"
    data[hook_offset:hook_offset + 6] = hook_jump

    checksum_offset = optional + 64
    struct.pack_into("<I", data, checksum_offset, 0)
    struct.pack_into("<I", data, checksum_offset,
                     pe_checksum(bytes(data), checksum_offset))

    with open(OUTPUT, "wb") as output_file:
        output_file.write(data)

    print("source sha256:", hashlib.sha256(original).hexdigest())
    print("output sha256:", hashlib.sha256(data).hexdigest())
    print("hook: 0x%08X -> 0x%08X" % (HOOK_VA, new_va))
    print("armed flag: 0x%08X" % armed_va)
    print("stub size: %d bytes; section raw size: %d bytes" %
          (virtual_size, raw_size))
    print("created:", OUTPUT)


if __name__ == "__main__":
    main()