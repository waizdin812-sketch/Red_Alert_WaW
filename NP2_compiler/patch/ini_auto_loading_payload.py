from __future__ import print_function

import struct

HOOK_RETURN_VA = 0x004FB650
AI_RETURN_VA = 0x004501B4
COMPLETED_PRODUCTION_VA = 0x004CA1A0
RULES_INI_POINTER_VA = 0x00887048
CCINI_VTABLE_VA = 0x007E1AF4
INI_READ_STRING_VA = 0x00528A10
INFANTRY_TYPE_ARRAY_VA = 0x00A8E348
UNIT_TYPE_ARRAY_VA = 0x00A83CE0
PASSENGERS_ADD_VA = 0x004733A0
ENTERED_OPEN_TOPPED_VA = 0x00710470
ENTER_AS_PASSENGER_VA = 0x004DE630

TYPE_ID_OFFSET = 0x24
OWNER_OFFSET = 0x21C
LOCATION_OFFSET = 0x9C
PASSENGERS_OFFSET = 0x114
TRANSPORTER_OFFSET = 0x11C
OPEN_TOPPED_OFFSET = 0x5E4
PASSENGER_CAPACITY_OFFSET = 0x5E0
CREATE_OBJECT_SLOT = 0x8C
SET_LOCATION_SLOT = 0x1B4
REMOVE_SLOT = 0xD4
AUTOLOAD_BUFFER_SIZE = 0x20
PASSENGER_BUFFER_SIZE = 0x200
LOCAL_SIZE = 0x240
MAX_LOADED = 32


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
        return bytes(self.code), dict(self.labels)


def build_stub(stub_va, with_metadata=False):
    x = X86(stub_va)
    x.emit(b"\x8B\xCB")
    x.call(COMPLETED_PRODUCTION_VA)
    x.branch(b"\xE8", "load_passengers")
    x.jump(HOOK_RETURN_VA)

    # BuildingClass's AI factory keeps the delivered object in EDI and the
    # building in ESI. Preserve the native completion result and both registers.
    x.label("ai_factory")
    x.call(COMPLETED_PRODUCTION_VA)
    x.emit(b"\x56\x8B\xF7")
    x.branch(b"\xE8", "load_passengers")
    x.emit(b"\x5E")
    x.jump(AI_RETURN_VA)

    x.label("load_passengers")
    x.emit(b"\x9C\x60\x81\xEC" + struct.pack("<I", LOCAL_SIZE))

    # +00 transport, +04 type, +08 owner, +0C ini, +10 next token,
    # +14 loaded, +18 passenger type, +1C passenger, +20 bool, +40 list.
    x.emit(b"\x85\xF6")
    x.branch(b"\x0F\x84", "done")
    x.emit(b"\x89\x34\x24\x8B\x06\x8B\xCE")
    x.emit(b"\xFF\x90\x84\x00\x00\x00")
    x.emit(b"\x85\xC0")
    x.branch(b"\x0F\x84", "done")
    x.emit(b"\x89\x44\x24\x04")
    x.emit(b"\x8B\x34\x24\x8B\x86" + struct.pack("<I", OWNER_OFFSET))
    x.emit(b"\x85\xC0")
    x.branch(b"\x0F\x84", "done")
    x.emit(b"\x89\x44\x24\x08")
    x.emit(b"\xA1" + struct.pack("<I", RULES_INI_POINTER_VA))
    x.emit(b"\x85\xC0")
    x.branch(b"\x0F\x84", "done")
    x.emit(b"\x81\x38" + struct.pack("<I", CCINI_VTABLE_VA))
    x.branch(b"\x0F\x85", "done")
    x.emit(b"\x89\x44\x24\x0C")

    # Read [type] AutoLoad.
    x.emit(b"\x8D\x7C\x24\x20\x31\xC0\xB9" +
           struct.pack("<I", AUTOLOAD_BUFFER_SIZE // 4) + b"\xF3\xAB")
    x.emit(b"\x68" + struct.pack("<I", AUTOLOAD_BUFFER_SIZE))
    x.emit(b"\x8D\x44\x24\x24\x50\x68")
    x.address("empty_string")
    x.emit(b"\x68")
    x.address("key_autoload")
    # Four arguments are already pushed here. Saved type at local +4 is now
    # [esp+14h], and saved CCINIClass* at local +0Ch is [esp+20h].
    x.emit(b"\x8B\x44\x24\x14\x83\xC0" + bytes((TYPE_ID_OFFSET,)) + b"\x50")
    x.emit(b"\x8B\x4C\x24\x20")
    x.call(INI_READ_STRING_VA)
    x.emit(b"\x85\xC0")
    x.branch(b"\x0F\x84", "done")

    # Trim both ends and parse yes/true/on/1 case-insensitively.
    x.emit(b"\x8D\x74\x24\x20")
    x.label("bool_trim_left")
    x.emit(b"\x8A\x06\x3C\x20")
    x.branch(b"\x0F\x84", "bool_left_next")
    x.emit(b"\x3C\x09")
    x.branch(b"\x0F\x85", "bool_compare")
    x.label("bool_left_next")
    x.emit(b"\x46")
    x.branch(b"\xE9", "bool_trim_left")
    x.label("bool_compare")
    x.emit(b"\x89\xF7")
    x.label("bool_find_end")
    x.emit(b"\x80\x3F\x00")
    x.branch(b"\x0F\x84", "bool_trim_right")
    x.emit(b"\x47")
    x.branch(b"\xE9", "bool_find_end")
    x.label("bool_trim_right")
    x.emit(b"\x39\xF7")
    x.branch(b"\x0F\x86", "bool_ready")
    x.emit(b"\x8A\x47\xFF\x3C\x20")
    x.branch(b"\x0F\x84", "bool_right_cut")
    x.emit(b"\x3C\x09")
    x.branch(b"\x0F\x85", "bool_ready")
    x.label("bool_right_cut")
    x.emit(b"\x4F\xC6\x07\x00")
    x.branch(b"\xE9", "bool_trim_right")
    x.label("bool_ready")
    for label in ("str_yes", "str_true", "str_on", "str_one"):
        x.emit(b"\x56\x68")
        x.address(label)
        x.branch(b"\xE8", "ascii_ieq")
        x.emit(b"\x83\xC4\x08\x84\xC0")
        x.branch(b"\x0F\x85", "enabled")
    x.branch(b"\xE9", "done")

    # Read [type] AutoLoadInf, followed by AutoLoadUnit.  The type selector
    # at local +20 tells the common parser which native type array to search.
    x.label("enabled")
    x.emit(b"\xC7\x44\x24\x20\x00\x00\x00\x00")
    x.emit(b"\x8D\x7C\x24\x40\x31\xC0\xB9" +
           struct.pack("<I", PASSENGER_BUFFER_SIZE // 4) + b"\xF3\xAB")
    x.emit(b"\x68" + struct.pack("<I", PASSENGER_BUFFER_SIZE))
    x.emit(b"\x8D\x84\x24\x44\x00\x00\x00\x50\x68")
    x.address("empty_string")
    x.emit(b"\x68")
    x.address("key_autoloadinf")
    x.emit(b"\x8B\x44\x24\x14\x83\xC0" + bytes((TYPE_ID_OFFSET,)) + b"\x50")
    x.emit(b"\x8B\x4C\x24\x20")
    x.call(INI_READ_STRING_VA)
    x.emit(b"\x85\xC0")
    x.branch(b"\x0F\x84", "unit_start")
    x.emit(b"\x80\x7C\x24\x40\x00")
    x.branch(b"\x0F\x84", "unit_start")
    x.branch(b"\xE9", "list_start")

    # Read [type] AutoLoadUnit after the infantry list, or as the only list.
    x.label("unit_start")
    x.emit(b"\xC7\x44\x24\x20\x01\x00\x00\x00")
    x.emit(b"\x8D\x7C\x24\x40\x31\xC0\xB9" +
           struct.pack("<I", PASSENGER_BUFFER_SIZE // 4) + b"\xF3\xAB")
    x.emit(b"\x68" + struct.pack("<I", PASSENGER_BUFFER_SIZE))
    x.emit(b"\x8D\x84\x24\x44\x00\x00\x00\x50\x68")
    x.address("empty_string")
    x.emit(b"\x68")
    x.address("key_autoloadunit")
    x.emit(b"\x8B\x44\x24\x14\x83\xC0" + bytes((TYPE_ID_OFFSET,)) + b"\x50")
    x.emit(b"\x8B\x4C\x24\x20")
    x.call(INI_READ_STRING_VA)
    x.emit(b"\x85\xC0")
    x.branch(b"\x0F\x84", "done")
    x.emit(b"\x80\x7C\x24\x40\x00")
    x.branch(b"\x0F\x84", "done")

    x.label("list_start")
    x.emit(b"\xC7\x44\x24\x14\x00\x00\x00\x00")
    x.emit(b"\x8D\x44\x24\x40\x89\x44\x24\x10")

    # Split comma-separated tokens in-place and trim spaces/tabs.
    x.label("token_loop")
    x.emit(b"\x83\x7C\x24\x14" + bytes((MAX_LOADED,)))
    x.branch(b"\x0F\x8D", "done")
    x.emit(b"\x8B\x74\x24\x10")
    x.label("token_trim_left")
    x.emit(b"\x8A\x06\x3C\x20")
    x.branch(b"\x0F\x84", "token_left_next")
    x.emit(b"\x3C\x09")
    x.branch(b"\x0F\x85", "token_start")
    x.label("token_left_next")
    x.emit(b"\x46")
    x.branch(b"\xE9", "token_trim_left")
    x.label("token_start")
    x.emit(b"\x89\xF7\x89\xF3")
    x.label("token_scan")
    x.emit(b"\x8A\x03\x84\xC0")
    x.branch(b"\x0F\x84", "token_last")
    x.emit(b"\x3C\x2C")
    x.branch(b"\x0F\x84", "token_comma")
    x.emit(b"\x43")
    x.branch(b"\xE9", "token_scan")
    x.label("token_comma")
    x.emit(b"\xC6\x03\x00\x8D\x43\x01\x89\x44\x24\x10")
    x.branch(b"\xE9", "token_trim_right")
    x.label("token_last")
    x.emit(b"\xC7\x44\x24\x10\x00\x00\x00\x00")
    x.label("token_trim_right")
    x.emit(b"\x39\xFB")
    x.branch(b"\x0F\x86", "token_ready")
    x.emit(b"\x8A\x43\xFF\x3C\x20")
    x.branch(b"\x0F\x84", "token_right_cut")
    x.emit(b"\x3C\x09")
    x.branch(b"\x0F\x85", "token_ready")
    x.label("token_right_cut")
    x.emit(b"\x4B\xC6\x03\x00")
    x.branch(b"\xE9", "token_trim_right")
    x.label("token_ready")
    x.emit(b"\x80\x3F\x00")
    x.branch(b"\x0F\x84", "token_advance")

    # Find matching InfantryTypeClass or UnitTypeClass ID.
    x.emit(b"\x83\x7C\x24\x20\x00")
    x.branch(b"\x0F\x85", "use_unit_type_array")
    x.emit(b"\x8B\x1D" + struct.pack("<I", INFANTRY_TYPE_ARRAY_VA + 4))
    x.emit(b"\x8B\x2D" + struct.pack("<I", INFANTRY_TYPE_ARRAY_VA + 0x10))
    x.branch(b"\xE9", "type_array_ready")
    x.label("use_unit_type_array")
    x.emit(b"\x8B\x1D" + struct.pack("<I", UNIT_TYPE_ARRAY_VA + 4))
    x.emit(b"\x8B\x2D" + struct.pack("<I", UNIT_TYPE_ARRAY_VA + 0x10))
    x.label("type_array_ready")
    x.emit(b"\x85\xDB")
    x.branch(b"\x0F\x84", "token_advance")
    x.emit(b"\x85\xED")
    x.branch(b"\x0F\x8E", "token_advance")
    x.emit(b"\x31\xD2")
    x.label("find_type")
    x.emit(b"\x8B\x04\x93\x85\xC0")
    x.branch(b"\x0F\x84", "next_type")
    x.emit(b"\x89\x44\x24\x18\x52")
    x.emit(b"\x8D\x48" + bytes((TYPE_ID_OFFSET,)) + b"\x57\x51")
    x.branch(b"\xE8", "ascii_ieq")
    x.emit(b"\x83\xC4\x08\x5A\x84\xC0")
    x.branch(b"\x0F\x85", "type_found")
    x.label("next_type")
    x.emit(b"\x42\x39\xEA")
    x.branch(b"\x0F\x8C", "find_type")
    x.branch(b"\xE9", "token_advance")

    x.label("type_found")
    x.emit(b"\x8B\x44\x24\x18\x8B\x34\x24")
    x.emit(b"\x83\x7C\x24\x14" + bytes((MAX_LOADED,)))
    x.branch(b"\x0F\x8D", "done")

    # Respect the transport's native passenger capacity before constructing
    # another object.  The old code inserted every configured item directly,
    # so a one-seat FV given AutoLoadInf=E1,E1,SHK could exceed its passenger
    # list capacity on every production and destabilize AI matches.
    x.emit(b"\x8B\x44\x24\x04\x8B\x88" +
           struct.pack("<I", PASSENGER_CAPACITY_OFFSET) + b"\x85\xC9")
    x.branch(b"\x0F\x8E", "done")
    x.emit(b"\x8B\x04\x24\x39\x88" + struct.pack("<I", PASSENGERS_OFFSET))
    x.branch(b"\x0F\x8D", "done")

    # Create, remove from map, and attach using proven native APIs.
    x.emit(b"\x8B\x6C\x24\x18\x8B\x45\x00\x8B\xCD")
    x.emit(b"\xFF\x74\x24\x08\xFF\x90" + struct.pack("<I", CREATE_OBJECT_SLOT))
    x.emit(b"\x85\xC0")
    x.branch(b"\x0F\x84", "done")
    x.emit(b"\x89\x44\x24\x1C\x8B\x10\x8B\xC8")
    x.emit(b"\x8B\x34\x24\x8D\x86" + struct.pack("<I", LOCATION_OFFSET) + b"\x50")
    x.emit(b"\xFF\x92" + struct.pack("<I", SET_LOCATION_SLOT))
    x.emit(b"\x8B\x44\x24\x1C\x8B\x10\x8B\xC8")
    x.emit(b"\xFF\x92" + struct.pack("<I", REMOVE_SLOT))
    # Establish the transporter relationship before notifying OpenTopped
    # passengers.  Then use the native EnterAsPassenger routine, which updates
    # the transport's passenger list and applies its gunner/turret bookkeeping.
    x.emit(b"\x8B\x7C\x24\x04\x8B\x34\x24\x8B\x44\x24\x1C\x89\xB0" +
           struct.pack("<I", TRANSPORTER_OFFSET))
    x.emit(b"\x80\xBF" +
           struct.pack("<I", OPEN_TOPPED_OFFSET) + b"\x00")
    x.branch(b"\x0F\x84", "not_open_topped")
    x.emit(b"\xFF\x74\x24\x1C\x8B\xCE")
    x.call(ENTERED_OPEN_TOPPED_VA)
    x.label("not_open_topped")
    x.emit(b"\x8B\x34\x24\x8B\x44\x24\x1C")
    x.emit(b"\x50\x8B\xCE")
    x.call(ENTER_AS_PASSENGER_VA)
    x.emit(b"\xFF\x44\x24\x14")
    x.label("token_advance")
    x.emit(b"\x83\x7C\x24\x10\x00")
    x.branch(b"\x0F\x85", "token_loop")
    x.emit(b"\x83\x7C\x24\x20\x00")
    x.branch(b"\x0F\x84", "unit_start")
    x.branch(b"\xE9", "done")

    # Exact ASCII case-insensitive compare.
    x.label("ascii_ieq")
    x.emit(b"\x56\x8B\x44\x24\x08\x8B\x54\x24\x0C")
    x.label("ieq_loop")
    # Keep EDX intact: it is the right-hand string pointer.  The old code
    # loaded the byte into DH, corrupting that pointer on the first compare.
    x.emit(b"\x8A\x08\x8A\x2A\x80\xF9\x41")
    x.branch(b"\x0F\x82", "ieq_a_done")
    x.emit(b"\x80\xF9\x5A")
    x.branch(b"\x0F\x87", "ieq_a_done")
    x.emit(b"\x80\xC9\x20")
    x.label("ieq_a_done")
    x.emit(b"\x80\xFD\x41")
    x.branch(b"\x0F\x82", "ieq_b_done")
    x.emit(b"\x80\xFD\x5A")
    x.branch(b"\x0F\x87", "ieq_b_done")
    x.emit(b"\x80\xCD\x20")
    x.label("ieq_b_done")
    # Compare the normalized bytes: CH (right string) against CL (left).
    x.emit(b"\x38\xE9")
    x.branch(b"\x0F\x85", "ieq_false")
    x.emit(b"\x84\xC9")
    x.branch(b"\x0F\x84", "ieq_true")
    x.emit(b"\x40\x42")
    x.branch(b"\xE9", "ieq_loop")
    x.label("ieq_false")
    x.emit(b"\x31\xC0\x5E\xC3")
    x.label("ieq_true")
    x.emit(b"\xB0\x01\x5E\xC3")

    x.label("done")
    x.emit(b"\x81\xC4" + struct.pack("<I", LOCAL_SIZE) + b"\x61\x9D")
    x.emit(b"\xC3")
    x.label("key_autoload")
    x.emit(b"AutoLoad\0")
    x.label("key_autoloadinf")
    x.emit(b"AutoLoadInf\0")
    x.label("key_autoloadunit")
    x.emit(b"AutoLoadUnit\0")
    x.label("empty_string")
    x.emit(b"\0")
    for label, value in (("str_yes", b"yes\0"), ("str_true", b"true\0"),
                         ("str_on", b"on\0"), ("str_one", b"1\0")):
        x.label(label)
        x.emit(value)
    stub, labels = x.finish()
    return (stub, labels) if with_metadata else stub
