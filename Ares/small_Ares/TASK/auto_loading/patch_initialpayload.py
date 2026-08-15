from __future__ import print_function

import hashlib
import os
import struct


ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
SOURCE = os.path.join(ROOT, "gamemd_initmoney.exe")
OUTPUT = os.environ.get(
    "INITIALPAYLOAD_OUTPUT",
    os.path.join(ROOT, "gamemd.exe"),
)

EXPECTED_TIMESTAMP = 0x3BDF544E
EXPECTED_SOURCE_SHA256 = "b54db97f7ecf7b7c6b07f2064b9fd938e95ccf83c12f90be725c94b8dab9a2b1"
SECTION_NAME = b".imny\0\0\0"

HOOK_VA = 0x004D718C
HOOK_RETURN_VA = 0x004D7192
EXPECTED_HOOK = bytes.fromhex("8B 86 74 06 00 00")  # mov eax,[esi+674]
# [0x00A8022C] is a pointer to the house-pointer table. The first entry is
# the player HouseClass and the next entry is the AI HouseClass.
PLAYER_POINTER_TABLE_VA = 0x00A8022C
INFANTRY_TYPE_ARRAY_VA = 0x00A8E348
ENTERED_OPEN_TOPPED_VA = 0x00710470
PASSENGERS_ADD_VA = 0x004733A0
TECHNOTYPE_PASSENGERS_OFFSET = 0xAC
MONEY_STUB_OFFSET_IN_IMNY = 0x26
EXPECTED_MONEY_INSTRUCTION = bytes.fromhex("C7 80 0C 03 00 00 0A 00 00 00")
INITIAL_MONEY = 888888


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
        self.rel32_fixups = []
        self.abs32_fixups = []

    def emit(self, data):
        self.code.extend(data)

    def label(self, name):
        if name in self.labels:
            raise ValueError("duplicate label: " + name)
        self.labels[name] = len(self.code)

    def branch(self, opcode, label):
        self.emit(opcode)
        self.rel32_fixups.append((len(self.code), label))
        self.emit(b"\0\0\0\0")

    def call_va(self, target_va):
        next_va = self.base_va + len(self.code) + 5
        self.emit(b"\xE8" + struct.pack("<i", target_va - next_va))

    def jump_va(self, target_va):
        next_va = self.base_va + len(self.code) + 5
        self.emit(b"\xE9" + struct.pack("<i", target_va - next_va))

    def finish(self):
        for offset, label in self.rel32_fixups:
            if label not in self.labels:
                raise ValueError("undefined label: " + label)
            displacement = self.labels[label] - (offset + 4)
            struct.pack_into("<i", self.code, offset, displacement)
        for offset, label in self.abs32_fixups:
            if label not in self.labels:
                raise ValueError("undefined label: " + label)
            struct.pack_into("<I", self.code, offset,
                             self.base_va + self.labels[label])
        return bytes(self.code)


def emit_debug_stage(x, stage):
    # One non-calling, non-stack-touching diagnostic write. MOV preserves all
    # flags and registers, so it is safe even at the raw hook entry.
    x.emit(b"\xC7\x05")
    x.abs32_fixups.append((len(x.code), "debug_stage"))
    x.emit(b"\0\0\0\0" + struct.pack("<I", stage))


def emit_store_abs(x, opcode, label):
    x.emit(opcode)
    x.abs32_fixups.append((len(x.code), label))
    x.emit(b"\0\0\0\0")


def build_stub(stub_va):
    x = X86(stub_va)

    # Preserve the complete hook-site machine state. The original instruction
    # changes no flags, so flags are restored immediately before returning.
    x.emit(b"\x9C\x60\x83\xEC\x20")         # pushfd; pushad; eight stable locals

    # FootClass::Put is re-entrant: creating/placing each E1 enters this hook
    # again before the outer transport payload operation has finished.  Block
    # nested invocations so they only replay the overwritten instruction.
    x.emit(b"\x80\x3D")
    x.abs32_fixups.append((len(x.code), "payload_busy"))
    x.emit(b"\0\0\0\0\x00")                    # cmp byte ptr [payload_busy],0
    x.branch(b"\x0F\x85", "nested_done")

    # Ares creates initial payload here, when FootClass::Put has actually put
    # the produced unit on the map. ESI is the FootClass being placed.
    # FootClass::Put is re-entrant and handles every movable object. Keep the
    # diagnostic stage unchanged until this object is positively identified
    # as BFRT/FORTRESS, so ordinary and recursive Put calls cannot overwrite
    # the target transport's result.
    x.emit(b"\x85\xF6")                         # test esi,esi
    x.branch(b"\x0F\x84", "done")
    # Preserve the hook-entry FootClass before the virtual GetTechnoType call.
    # ESI is not a reliable source after crossing an arbitrary virtual call.
    x.emit(b"\x89\x74\x24\x10")               # stable local [esp+10] = transport

    # GetTechnoType through the verified virtual slot. Stock YR uses BFRT,
    # while the verified production log for this project reported FORTRESS.
    # Accept both IDs; the payload infantry ID remains the numeric E1.
    x.emit(b"\x8B\x06\x8B\xCE")               # mov eax,[esi]; mov ecx,esi
    x.emit(b"\xFF\x90\x84\x00\x00\x00")     # call dword ptr [eax+84]
    x.emit(b"\x85\xC0")
    x.branch(b"\x0F\x84", "done")
    x.emit(b"\x81\x78\x24\x42\x46\x52\x54") # cmp dword [eax+24],'BFRT'
    x.branch(b"\x0F\x85", "try_fortress")
    x.emit(b"\x80\x78\x28\x00")             # BFRT terminator
    x.branch(b"\x0F\x84", "transport_found")
    x.branch(b"\xE9", "done")
    x.label("try_fortress")
    x.emit(b"\x81\x78\x24\x46\x4F\x52\x54") # cmp dword [eax+24],'FORT'
    x.branch(b"\x0F\x85", "done")
    x.emit(b"\x81\x78\x28\x52\x45\x53\x53") # cmp dword [eax+28],'RESS'
    x.branch(b"\x0F\x85", "done")
    x.emit(b"\x80\x78\x2C\x00")             # cmp byte [eax+2C],0
    x.branch(b"\x0F\x85", "done")
    x.branch(b"\xE9", "transport_found")
    x.label("transport_found")
    x.emit(b"\xC6\x05")
    x.abs32_fixups.append((len(x.code), "payload_busy"))
    x.emit(b"\0\0\0\0\x01")                    # payload_busy = true
    x.emit(b"\x89\xC7")                         # mov edi,eax (BFRT type)
    x.emit(b"\x89\x7C\x24\x18")               # stable local [esp+18] = transport type
    x.emit(b"\x8B\x74\x24\x10\x8B\x86\x1C\x02\x00\x00\x89\x44\x24\x1C") # stable owner
    emit_store_abs(x, b"\x89\x35", "debug_transport")  # transport = stable esi
    x.emit(b"\x31\xC0")                         # clear stale passenger pointers
    for label in ("debug_passenger_0", "debug_passenger_1",
                  "debug_passenger_2", "debug_passenger_3"):
        emit_store_abs(x, b"\xA3", label)        # mov [absolute],eax
    emit_debug_stage(x, 0x30)

    # +0x21C is TechnoClass::Owner. This is corroborated by the YRpp layout
    # and by jizhiduqu3.py's live unit enumeration for all Techno subclasses.
    x.emit(b"\xA1" + struct.pack("<I", PLAYER_POINTER_TABLE_VA))
    x.emit(b"\x8B\x00")                         # player = [[0x00A8022C]]
    x.emit(b"\x85\xC0")                         # test eax,eax
    x.branch(b"\x0F\x84", "fail_player")
    x.emit(b"\x8B\x74\x24\x10\x39\x86\x1C\x02\x00\x00") # cmp [transport+21C],eax
    x.branch(b"\x0F\x85", "fail_owner")

    # Locate E1 in InfantryTypeClass::Array. Layout: Items +4, Count +10.
    x.emit(b"\x8B\x1D" + struct.pack("<I", INFANTRY_TYPE_ARRAY_VA + 4))
    x.emit(b"\x8B\x0D" + struct.pack("<I", INFANTRY_TYPE_ARRAY_VA + 0x10))
    x.emit(b"\x85\xDB")                         # test ebx,ebx
    x.branch(b"\x0F\x84", "fail_e1_array")
    x.emit(b"\x85\xC9")                         # test ecx,ecx
    x.branch(b"\x0F\x8E", "fail_e1_array")
    x.emit(b"\x31\xD2")                         # xor edx,edx
    x.label("find_e1")
    x.emit(b"\x8B\x04\x93")                   # mov eax,[ebx+edx*4]
    x.emit(b"\x85\xC0")
    x.branch(b"\x0F\x84", "next_type")
    x.emit(b"\x66\x81\x78\x24\x45\x31")   # cmp word [eax+24],'E1'
    x.branch(b"\x0F\x85", "next_type")
    x.emit(b"\x80\x78\x26\x00")             # cmp byte [eax+26],0
    x.branch(b"\x0F\x84", "e1_found")
    x.label("next_type")
    x.emit(b"\x42\x39\xCA")                   # inc edx; cmp edx,ecx
    x.branch(b"\x0F\x8C", "find_e1")
    x.branch(b"\xE9", "fail_e1_missing")

    x.label("e1_found")
    x.emit(b"\x89\xC5")                         # mov ebp,eax (E1 type)
    x.emit(b"\x89\x6C\x24\x14")               # stable local [esp+14] = E1 type
    emit_debug_stage(x, 0x41)
    x.emit(b"\x31\xDB\x89\x5C\x24\x0C")     # stable loop index = 0
    x.label("create_loop")
    x.emit(b"\x8B\x74\x24\x10\x8B\x6C\x24\x14") # restore transport and E1 type
    x.emit(b"\x8B\x5C\x24\x0C")               # restore loop index
    emit_debug_stage(x, 0x43)

    # Passengers is embedded at TechnoClass+0x114. In this executable build,
    # the transport instance's passenger capacity is stored at +0xAC.
    x.emit(b"\x8B\x74\x24\x10\x8B\x86\x14\x01\x00\x00") # restore transport; NumPassengers
    x.emit(b"\x89\x44\x24\x04")               # save count in local [esp+4]
    x.emit(b"\x8B\x4C\x24\x04")               # restore count
    x.emit(b"\x3B\x8E" + struct.pack("<I", TECHNOTYPE_PASSENGERS_OFFSET))
    x.branch(b"\x0F\x8D", "fail_capacity")
    # The transport type was already resolved before entering this loop. Do not
    # call GetTechnoType here: virtual calls may clobber ESI/EBP, which hold the
    # transport and E1 type in the surrounding hand-written stub.
    x.emit(b"\x8B\x7C\x24\x18")               # restore EDI = transport type
    x.emit(b"\xF2\x0F\x10\x85\x80\x03\x00\x00") # movsd xmm0,[ebp+380] Size
    x.emit(b"\x66\x0F\x2F\x87\x88\x03\x00\x00") # comisd xmm0,[edi+388]
    x.branch(b"\x0F\x87", "fail_size_limit")

    # InfantryTypeClass::CreateObject(owner): virtual slot 0x8C.
    x.emit(b"\x8B\x74\x24\x10\x8B\x6C\x24\x14") # restore transport and E1 type
    # Refresh the local player pointer immediately before construction. This
    # build's verified player HouseClass is [[0x00A8022C]], not [0x00A8022C].
    x.emit(b"\xA1" + struct.pack("<I", PLAYER_POINTER_TABLE_VA))
    x.emit(b"\x8B\x00")                         # player = [[0x00A8022C]]
    x.emit(b"\x89\x44\x24\x1C")               # stable owner = HouseClass::Player
    x.emit(b"\x8B\x45\x00\x8B\xCD")         # mov eax,[ebp]; mov ecx,ebp
    x.emit(b"\xFF\x74\x24\x1C")               # push stable transport owner
    x.emit(b"\xFF\x90\x8C\x00\x00\x00")     # call [eax+8C]
    x.emit(b"\x85\xC0")
    x.branch(b"\x0F\x84", "fail_create")
    # Force the newly created Techno's Owner from the stable transport pointer.
    # Do not use [esp+1C] here: the virtual call may change the stack layout.
    x.emit(b"\x8B\x54\x24\x10\x8B\x92\x1C\x02\x00\x00") # edx=transport.Owner
    x.emit(b"\x89\x90\x1C\x02\x00\x00")               # E1.Owner=edx
    emit_debug_stage(x, 0x53)
    x.emit(b"\x89\x04\x24")                   # mov [esp],eax (passenger)
    # Persist every pointer so an external reader can follow the object after
    # the game mutates the list.
    x.emit(b"\x8B\x5C\x24\x0C\x89\x04\x9D")
    x.abs32_fixups.append((len(x.code), "debug_passenger_0"))
    x.emit(b"\0\0\0\0")                        # mov [passengers+ebx*4],eax

    # Follow Ares InitialPayload ordering exactly: SetLocation, Remove/Limbo,
    # EnteredOpenTopped, Transporter assignment, then AddPassenger. Calling
    # EnteredOpenTopped after AddPassenger makes the game tear the new link down.
    x.emit(b"\x8B\x04\x24\x8B\x10\x8B\xC8") # passenger; vtable
    x.emit(b"\x8B\x74\x24\x10\x8D\x46\x9C\x50") # restore transport; push coord
    x.emit(b"\xFF\x92\xB4\x01\x00\x00")     # call [edx+1B4]
    x.emit(b"\x8B\x04\x24")                    # passenger
    emit_debug_stage(x, 0x56)
    x.emit(b"\xC6\x80\xD5\x03\x00\x00\x01") # passenger->IsInPlayfield=true
    x.emit(b"\x8B\xC8\x8B\x10\xFF\x92\xD4\x00\x00\x00") # passenger->Limbo()
    emit_debug_stage(x, 0x57)
    x.emit(b"\x8B\x74\x24\x10\xFF\x34\x24\x8B\xCE") # restore transport; push passenger; this=BFRT
    x.call_va(ENTERED_OPEN_TOPPED_VA)
    x.emit(b"\x8B\x74\x24\x10\x8B\x86\x14\x01\x00\x00") # restore transport; old NumPassengers
    x.emit(b"\x89\x44\x24\x08")               # save in stable local [esp+8]
    x.emit(b"\x8B\x04\x24\x89\xB0\x1C\x01\x00\x00") # Transporter=BFRT
    emit_debug_stage(x, 0x58)
    # Call the verified PassengersClass primitive used by Ares itself.  Its
    # this pointer is &transport->Passengers, not the transport object.
    x.emit(b"\x8B\x74\x24\x10\xFF\x34\x24\x8D\x8E\x14\x01\x00\x00") # restore transport; push passenger; ecx=&Passengers
    x.call_va(PASSENGERS_ADD_VA)
    emit_debug_stage(x, 0x61)
    x.emit(b"\x8B\x44\x24\x08")               # restore old NumPassengers
    x.emit(b"\x8B\x74\x24\x10\x39\x86\x14\x01\x00\x00") # restore transport; cmp NumPassengers
    x.branch(b"\x0F\x8E", "fail_add_count")
    x.emit(b"\x83\xBE\x18\x01\x00\x00\x00") # cmp FirstPassenger,0
    x.branch(b"\x0F\x84", "fail_add_link")
    emit_debug_stage(x, 0x60)
    x.emit(b"\xFF\x44\x24\x0C\x83\x7C\x24\x0C\x04") # ++index; cmp index,4
    x.branch(b"\x0F\x8C", "create_loop")
    emit_debug_stage(x, 0x70)
    x.branch(b"\xE9", "done")

    for label, stage in (("fail_player", 0x12),
                         ("fail_owner", 0x13),
                         ("fail_e1_array", 0x40),
                         ("fail_e1_missing", 0x42),
                         ("fail_capacity", 0x50),
                          ("fail_size_limit", 0x51),
                         ("fail_create", 0x52),
                         ("fail_add_count", 0x54),
                         ("fail_add_link", 0x55)):
        x.label(label)
        emit_debug_stage(x, stage)
        x.branch(b"\xE9", "done")

    x.label("done")
    # Clearing an already-clear byte is harmless for ordinary/non-target Put
    # calls. Nested calls jump here while the outer call is busy, so do not
    # clear the lock in that case: nested_done has its own epilogue.
    x.emit(b"\xC6\x05")
    x.abs32_fixups.append((len(x.code), "payload_busy"))
    x.emit(b"\0\0\0\0\x00")                    # payload_busy = false
    x.branch(b"\xE9", "restore")

    x.label("nested_done")
    x.label("restore")
    x.emit(b"\x83\xC4\x20\x61\x9D")         # discard locals; popad; popfd
    x.emit(EXPECTED_HOOK)                         # replay mov eax,[esi+674]
    x.jump_va(HOOK_RETURN_VA)

    x.label("debug_stage")
    x.emit(struct.pack("<I", 0))
    x.label("debug_transport")
    x.emit(struct.pack("<I", 0))
    x.label("debug_passenger_0")
    x.emit(struct.pack("<I", 0))
    x.label("debug_passenger_1")
    x.emit(struct.pack("<I", 0))
    x.label("debug_passenger_2")
    x.emit(struct.pack("<I", 0))
    x.label("debug_passenger_3")
    x.emit(struct.pack("<I", 0))
    x.label("payload_busy")
    x.emit(b"\0")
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
    characteristics = u32(data, imny_header + 36)
    if characteristics & 0xE0000000 != 0xE0000000:
        raise ValueError(".imny is not executable/readable/writable")

    virtual_size = u32(data, imny_header + 8)
    section_rva = u32(data, imny_header + 12)
    raw_size = u32(data, imny_header + 16)
    raw_offset = u32(data, imny_header + 20)
    append_offset = (virtual_size + 15) & ~15
    stub_va = image_base + section_rva + append_offset
    stub = build_stub(stub_va)
    if append_offset + len(stub) > raw_size:
        raise ValueError("BFRT stub does not fit in .imny")
    if any(data[raw_offset + append_offset:raw_offset + append_offset + len(stub)]):
        raise ValueError("target .imny range is not empty")

    money_offset = raw_offset + MONEY_STUB_OFFSET_IN_IMNY
    actual_money_instruction = bytes(
        data[money_offset:money_offset + len(EXPECTED_MONEY_INSTRUCTION)])
    if actual_money_instruction != EXPECTED_MONEY_INSTRUCTION:
        raise ValueError("unexpected initial-money instruction: " +
                         actual_money_instruction.hex(" "))

    hook_offset = rva_to_offset(data, section_table, section_count,
                                HOOK_VA - image_base)
    actual_hook = bytes(data[hook_offset:hook_offset + len(EXPECTED_HOOK)])
    if actual_hook != EXPECTED_HOOK:
        raise ValueError("unexpected hook bytes: " + actual_hook.hex(" "))

    data[raw_offset + append_offset:raw_offset + append_offset + len(stub)] = stub
    struct.pack_into("<I", data, money_offset + 6, INITIAL_MONEY)
    struct.pack_into("<I", data, imny_header + 8, append_offset + len(stub))
    hook_jump = b"\xE9" + struct.pack("<i", stub_va - (HOOK_VA + 5))
    data[hook_offset:hook_offset + 5] = hook_jump
    data[hook_offset + 5] = 0x90

    checksum_offset = optional + 64
    struct.pack_into("<I", data, checksum_offset, 0)
    struct.pack_into("<I", data, checksum_offset,
                     pe_checksum(bytes(data), checksum_offset))
    with open(OUTPUT, "wb") as output_file:
        output_file.write(data)

    print("source sha256:", source_hash)
    print("output sha256:", hashlib.sha256(data).hexdigest())
    print("BFRT Put hook: 0x%08X -> 0x%08X" % (HOOK_VA, stub_va))
    # The six diagnostic DWORDs are followed by the one-byte re-entry lock.
    # Search for the full tail so a run of zero bytes beginning inside the
    # first DWORD cannot produce an off-by-one debug address.
    debug_va = stub_va + build_stub(stub_va).rfind(b"\0" * 25)
    print("debug block address: 0x%08X" % debug_va)
    print("initial money:", INITIAL_MONEY)
    print("stub size: %d bytes; .imny virtual size: 0x%X" %
          (len(stub), append_offset + len(stub)))
    print("created:", OUTPUT)


if __name__ == "__main__":
    main()