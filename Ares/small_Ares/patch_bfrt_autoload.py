from __future__ import print_function

import hashlib
import os
import struct


ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
SOURCE = os.path.join(ROOT, "gamemd_initmoney.exe")
OUTPUT = os.environ.get(
    "BFRT_AUTOLOAD_OUTPUT", os.path.join(ROOT, "gamemd_initmoney_bfrt.exe"))

EXPECTED_TIMESTAMP = 0x3BDF544E
EXPECTED_SOURCE_SHA256 = "b54db97f7ecf7b7c6b07f2064b9fd938e95ccf83c12f90be725c94b8dab9a2b1"
SECTION_NAME = b".imny\0\0\0"
HOOK_VA = 0x004FB64B
HOOK_RETURN_VA = 0x004FB650
COMPLETED_PRODUCTION_VA = 0x004CA1A0
EXPECTED_HOOK = bytes.fromhex("E8 50 EB FC FF")
INFANTRY_TYPE_ARRAY_VA = 0x00A8E348
PASSENGERS_ADD_VA = 0x004733A0
ENTERED_OPEN_TOPPED_VA = 0x00710470

# Verified YR 1.001 object layout / virtual slots.
TYPE_ID_OFFSET = 0x24
OWNER_OFFSET = 0x21C
LOCATION_OFFSET = 0x9C
PASSENGERS_OFFSET = 0x114
FIRST_PASSENGER_OFFSET = 0x118
TRANSPORTER_OFFSET = 0x11C
OPEN_TOPPED_OFFSET = 0x5E4
CREATE_OBJECT_SLOT = 0x8C
SET_LOCATION_SLOT = 0x1B4
REMOVE_SLOT = 0xD4
TARGET_PASSENGERS = 4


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

    def call(self, va):
        next_va = self.base_va + len(self.code) + 5
        self.emit(b"\xE8" + struct.pack("<i", va - next_va))

    def jump(self, va):
        next_va = self.base_va + len(self.code) + 5
        self.emit(b"\xE9" + struct.pack("<i", va - next_va))

    def finish(self):
        for offset, name in self.rel32:
            if name not in self.labels:
                raise ValueError("undefined label: " + name)
            struct.pack_into("<i", self.code, offset,
                             self.labels[name] - (offset + 4))
        return bytes(self.code)


def build_stub(stub_va):
    x = X86(stub_va)

    # Replay the overwritten thiscall first. EBX is FactoryClass* here.
    x.emit(b"\x8B\xCB")                         # mov ecx,ebx
    x.call(COMPLETED_PRODUCTION_VA)

    # The stock call is allowed to return EAX/flags. Preserve the complete
    # post-call state while the optional payload operation runs.
    x.emit(b"\x9C\x60\x83\xEC\x18")         # pushfd; pushad; six locals
    x.emit(b"\x85\xF6")                         # test esi,esi
    x.branch(b"\x0F\x84", "done")
    x.emit(b"\x89\x74\x24\x0C")               # transport = entry ESI

    # UnitFromFactory gives a TechnoClass*. Use its virtual GetTechnoType slot
    # rather than assuming a concrete UnitClass layout.
    x.emit(b"\x8B\x06\x8B\xCE")
    x.emit(b"\xFF\x90\x84\x00\x00\x00")
    x.emit(b"\x85\xC0")
    x.branch(b"\x0F\x84", "done")
    x.emit(b"\x89\x44\x24\x14")               # transport type
    x.emit(b"\x81\x78" + bytes((TYPE_ID_OFFSET,)) + b"BFRT")
    x.branch(b"\x0F\x85", "done")
    x.emit(b"\x80\x78" + bytes((TYPE_ID_OFFSET + 4, 0)))
    x.branch(b"\x0F\x85", "done")

    # Production hook can run for every house. Create with the producing
    # transport's owner so every peer performs the same deterministic action.
    x.emit(b"\x8B\x74\x24\x0C")
    x.emit(b"\x8B\x86" + struct.pack("<I", OWNER_OFFSET))
    x.emit(b"\x85\xC0")
    x.branch(b"\x0F\x84", "done")
    x.emit(b"\x89\x44\x24\x10")               # owner

    # DynamicVectorClass layout: vtable +0, Items +4, Count +0x10.
    x.emit(b"\x8B\x1D" + struct.pack("<I", INFANTRY_TYPE_ARRAY_VA + 4))
    x.emit(b"\x8B\x0D" + struct.pack("<I", INFANTRY_TYPE_ARRAY_VA + 0x10))
    x.emit(b"\x85\xDB")
    x.branch(b"\x0F\x84", "done")
    x.emit(b"\x85\xC9")
    x.branch(b"\x0F\x8E", "done")
    x.emit(b"\x31\xD2")                         # index = 0
    x.label("find_e1")
    x.emit(b"\x8B\x04\x93\x85\xC0")
    x.branch(b"\x0F\x84", "next_type")
    x.emit(b"\x66\x81\x78" + bytes((TYPE_ID_OFFSET,)) + b"E1")
    x.branch(b"\x0F\x85", "next_type")
    x.emit(b"\x80\x78" + bytes((TYPE_ID_OFFSET + 2, 0)))
    x.branch(b"\x0F\x84", "e1_found")
    x.label("next_type")
    x.emit(b"\x42\x39\xCA")
    x.branch(b"\x0F\x8C", "find_e1")
    x.branch(b"\xE9", "done")

    x.label("e1_found")
    x.emit(b"\x89\x44\x24\x08")               # E1 type
    x.label("create_loop")
    x.emit(b"\x8B\x74\x24\x0C")
    x.emit(b"\x83\xBE" + struct.pack("<I", PASSENGERS_OFFSET) +
           bytes((TARGET_PASSENGERS,)))
    x.branch(b"\x0F\x8D", "done")

    # InfantryTypeClass::CreateObject(owner), slot 0x8C.
    x.emit(b"\x8B\x6C\x24\x08\x8B\x45\x00\x8B\xCD")
    x.emit(b"\xFF\x74\x24\x10")
    x.emit(b"\xFF\x90" + struct.pack("<I", CREATE_OBJECT_SLOT))
    x.emit(b"\x85\xC0")
    x.branch(b"\x0F\x84", "done")
    x.emit(b"\x89\x04\x24")                    # passenger

    # Match Ares' native initial-payload operation: location, Remove, optional
    # open-topped notification, Transporter, then PassengersClass::AddPassenger.
    x.emit(b"\x8B\x10\x8B\xC8")
    x.emit(b"\x8B\x74\x24\x0C\x8D\x86" +
           struct.pack("<I", LOCATION_OFFSET) + b"\x50")
    x.emit(b"\xFF\x92" + struct.pack("<I", SET_LOCATION_SLOT))
    x.emit(b"\x8B\x04\x24\x8B\x10\x8B\xC8")
    x.emit(b"\xFF\x92" + struct.pack("<I", REMOVE_SLOT))

    x.emit(b"\x8B\x7C\x24\x14")
    x.emit(b"\x80\xBF" + struct.pack("<I", OPEN_TOPPED_OFFSET) + b"\x00")
    x.branch(b"\x0F\x84", "not_open_topped")
    x.emit(b"\x8B\x74\x24\x0C\xFF\x34\x24\x8B\xCE")
    x.call(ENTERED_OPEN_TOPPED_VA)
    x.label("not_open_topped")

    x.emit(b"\x8B\x74\x24\x0C\x8B\x04\x24")
    x.emit(b"\x89\xB0" + struct.pack("<I", TRANSPORTER_OFFSET))
    x.emit(b"\x50\x8D\x8E" + struct.pack("<I", PASSENGERS_OFFSET))
    x.call(PASSENGERS_ADD_VA)
    x.branch(b"\xE9", "create_loop")

    x.label("done")
    x.emit(b"\x83\xC4\x18\x61\x9D")
    x.jump(HOOK_RETURN_VA)
    return x.finish()


def main():
    with open(SOURCE, "rb") as source_file:
        original = source_file.read()
    source_hash = hashlib.sha256(original).hexdigest()
    if source_hash != EXPECTED_SOURCE_SHA256:
        raise ValueError("unexpected gamemd_initmoney.exe SHA-256: " + source_hash)
    data = bytearray(original)

    pe_offset = u32(data, 0x3C)
    if data[pe_offset:pe_offset + 4] != b"PE\0\0":
        raise ValueError("invalid PE signature")
    file_header = pe_offset + 4
    section_count = u16(data, file_header + 2)
    if u32(data, file_header + 4) != EXPECTED_TIMESTAMP:
        raise ValueError("unexpected PE timestamp")
    optional_size = u16(data, file_header + 16)
    optional = file_header + 20
    if u16(data, optional) != 0x10B:
        raise ValueError("input is not PE32")
    image_base = u32(data, optional + 28)
    section_table = optional + optional_size

    imny_header = None
    for index in range(section_count):
        header = section_table + index * 40
        if bytes(data[header:header + 8]) == SECTION_NAME:
            imny_header = header
            break
    if imny_header is None:
        raise ValueError("gamemd_initmoney.exe has no .imny section")
    if u32(data, imny_header + 36) & 0xE0000000 != 0xE0000000:
        raise ValueError(".imny is not executable/readable/writable")

    virtual_size = u32(data, imny_header + 8)
    section_rva = u32(data, imny_header + 12)
    raw_size = u32(data, imny_header + 16)
    raw_offset = u32(data, imny_header + 20)
    append_offset = align(virtual_size, 16)
    stub_va = image_base + section_rva + append_offset
    stub = build_stub(stub_va)
    if append_offset + len(stub) > raw_size:
        raise ValueError("BFRT code cave does not fit in .imny")
    cave = data[raw_offset + append_offset:raw_offset + append_offset + len(stub)]
    if any(cave):
        raise ValueError("selected .imny code cave is not empty")

    hook_offset = rva_to_offset(data, section_table, section_count,
                                HOOK_VA - image_base)
    actual_hook = bytes(data[hook_offset:hook_offset + len(EXPECTED_HOOK)])
    if actual_hook != EXPECTED_HOOK:
        raise ValueError("unexpected hook bytes: " + actual_hook.hex(" "))

    data[raw_offset + append_offset:raw_offset + append_offset + len(stub)] = stub
    struct.pack_into("<I", data, imny_header + 8, append_offset + len(stub))
    data[hook_offset:hook_offset + 5] = (b"\xE9" + struct.pack(
        "<i", stub_va - (HOOK_VA + 5)))

    checksum_offset = optional + 64
    struct.pack_into("<I", data, checksum_offset, 0)
    struct.pack_into("<I", data, checksum_offset,
                     pe_checksum(bytes(data), checksum_offset))
    with open(OUTPUT, "wb") as output_file:
        output_file.write(data)

    print("source sha256:", source_hash)
    print("output sha256:", hashlib.sha256(data).hexdigest())
    print("BFRT hook: 0x%08X -> 0x%08X" % (HOOK_VA, stub_va))
    print("stub size: %d; .imny virtual size: 0x%X" %
          (len(stub), append_offset + len(stub)))
    print("created:", OUTPUT)


if __name__ == "__main__":
    main()