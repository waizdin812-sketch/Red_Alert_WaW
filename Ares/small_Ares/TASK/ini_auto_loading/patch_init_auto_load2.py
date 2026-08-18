from __future__ import print_function

import hashlib
import importlib.util
import os
import struct

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", ".."))
SOURCE = os.path.join(ROOT, "gamemd_357_jump.exe")
OUTPUT = os.environ.get(
    "INI_AUTOLOAD2_OUTPUT", os.path.join(ROOT, "gamemd_357_jump_autoload_ini2.exe"))
EXPECTED_SOURCE_SHA256 = "d33a5271b0b79ef6b3ff8160458e23e9a4346e075811970695497c12700c4e8f"
EXPECTED_TIMESTAMP = 0x3BDF544E
EXPECTED_HOOK = bytes.fromhex("E8 50 EB FC FF")
SECTION_NAME = b".aloi2\0\0"
SECTION_CHARACTERISTICS = 0xE0000020
HOOK_VA = 0x004FB64B

COMMON_PATH = os.path.join(os.path.dirname(__file__), "patch_bfrt_autoload.py")
spec = importlib.util.spec_from_file_location("autoload_ini2_common", COMMON_PATH)
common = importlib.util.module_from_spec(spec)
spec.loader.exec_module(common)

# 新增常量：ReadInteger 地址（legacy AutoLoadN 的 Count 字段）。
INI_READ_INTEGER_VA = 0x005276D0

# 扩大的局部栈。布局（相对 sub esp 后的 ESP 基准）：
#   +0x0000 transport        +0x0004 type            +0x0008 owner
#   +0x000C ini              +0x0010 next_token      +0x0014 loaded
#   +0x0018 entry_ptr(暂存)   +0x001C passenger(暂存)
#   +0x0020 autoload_buf(0x20)
#   +0x0040 autoloadinf_buf(0x200)
#   +0x0240 section_buf(0x20)        legacy 节名
#   +0x0260 transporter_buf(0x20)    legacy Transporter
#   +0x0280 passenger_buf(0x20)      legacy Passenger
#   +0x02A0 legacy_index / entry_index
#   +0x02A4 entry_count
#   +0x02A8 load_count
#   +0x02AC load_index
#   +0x02B0 entries[32]，每个 0x44：transporter[0x20] + passenger[0x20] + count(4)
#   +0x0B30 END
LOCAL_SIZE2 = 0x0B30
ENTRY_SIZE = 0x44
ENTRIES_OFFSET = 0x2B0
SECTION_BUF_OFFSET = 0x240
TRANSPORTER_BUF_OFFSET = 0x260
PASSENGER_BUF_OFFSET = 0x280
INDEX_OFFSET = 0x2A0
ENTRY_COUNT_OFFSET = 0x2A4
LOAD_COUNT_OFFSET = 0x2A8
LOAD_INDEX_OFFSET = 0x2AC


def build_stub2(stub_va, with_metadata=False):
    x = common.X86(stub_va)

    # 重放被覆盖的 thiscall，保护现场，分配局部栈。
    x.emit(b"\x8B\xCB")
    x.call(common.COMPLETED_PRODUCTION_VA)
    x.emit(b"\x9C\x60\x81\xEC" + struct.pack("<I", LOCAL_SIZE2))

    # ===== 入口验证 =====
    # transport (ESI)
    x.emit(b"\x85\xF6")
    x.branch(b"\x0F\x84", "done")
    x.emit(b"\x89\x34\x24")                                  # [esp+00] = transport
    # type = transport->GetTechnoType()
    x.emit(b"\x8B\x06\x8B\xCE")
    x.emit(b"\xFF\x90\x84\x00\x00\x00")
    x.emit(b"\x85\xC0")
    x.branch(b"\x0F\x84", "done")
    x.emit(b"\x89\x44\x24\x04")                              # [esp+04] = type
    # owner = transport->Owner
    x.emit(b"\x8B\x34\x24\x8B\x86" + struct.pack("<I", common.OWNER_OFFSET))
    x.emit(b"\x85\xC0")
    x.branch(b"\x0F\x84", "done")
    x.emit(b"\x89\x44\x24\x08")                              # [esp+08] = owner
    # ini = CCINIClass::INI_Rules，校验 vtable
    x.emit(b"\xA1" + struct.pack("<I", common.RULES_INI_POINTER_VA))
    x.emit(b"\x85\xC0")
    x.branch(b"\x0F\x84", "done")
    x.emit(b"\x81\x38" + struct.pack("<I", common.CCINI_VTABLE_VA))
    x.branch(b"\x0F\x85", "done")
    x.emit(b"\x89\x44\x24\x0C")                              # [esp+0C] = ini

    # ===== 读 [type] AutoLoad =====
    x.emit(b"\x8D\x7C\x24\x20\x31\xC0\xB9" +
           struct.pack("<I", common.AUTOLOAD_BUFFER_SIZE // 4) + b"\xF3\xAB")
    x.emit(b"\x68" + struct.pack("<I", common.AUTOLOAD_BUFFER_SIZE))
    x.emit(b"\x8D\x44\x24\x24\x50\x68")
    x.address("empty_string")
    x.emit(b"\x68")
    x.address("key_autoload")
    x.emit(b"\x8B\x44\x24\x14\x83\xC0" + bytes((common.TYPE_ID_OFFSET,)) + b"\x50")
    x.emit(b"\x8B\x4C\x24\x20")
    x.call(common.INI_READ_STRING_VA)
    x.emit(b"\x85\xC0")
    x.branch(b"\x0F\x84", "done")

    # ===== 解析 yes/true/on/1 =====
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
    # 不是布尔真值 → 走 legacy AutoLoadN。
    x.branch(b"\xE9", "legacy_mode")

    # ===== enabled：类型节模式 =====
    x.label("enabled")
    x.emit(b"\x8D\x7C\x24\x40\x31\xC0\xB9" +
           struct.pack("<I", common.PASSENGER_BUFFER_SIZE // 4) + b"\xF3\xAB")
    x.emit(b"\x68" + struct.pack("<I", common.PASSENGER_BUFFER_SIZE))
    x.emit(b"\x8D\x84\x24\x44\x00\x00\x00\x50\x68")
    x.address("empty_string")
    x.emit(b"\x68")
    x.address("key_autoloadinf")
    x.emit(b"\x8B\x44\x24\x14\x83\xC0" + bytes((common.TYPE_ID_OFFSET,)) + b"\x50")
    x.emit(b"\x8B\x4C\x24\x20")
    x.call(common.INI_READ_STRING_VA)
    x.emit(b"\x85\xC0")
    x.branch(b"\x0F\x84", "done")
    x.emit(b"\x80\x7C\x24\x40\x00")
    x.branch(b"\x0F\x84", "done")
    x.emit(b"\xC7\x44\x24\x14\x00\x00\x00\x00")               # loaded = 0
    x.emit(b"\x8D\x44\x24\x40\x89\x44\x24\x10")               # next_token = autoloadinf_buf

    # 逗号分词 + trim。
    x.label("token_loop")
    x.emit(b"\x83\x7C\x24\x14" + bytes((common.MAX_LOADED,)))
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

    # 查找类型 + 创建乘客。
    x.emit(b"\x89\xFE")                        # mov esi, edi  (token ID)
    x.branch(b"\xE8", "find_type_by_id")
    x.emit(b"\x85\xC0")
    x.branch(b"\x0F\x84", "token_advance")
    x.branch(b"\xE8", "do_create")
    x.emit(b"\x85\xC0")
    x.branch(b"\x0F\x84", "token_advance")
    x.emit(b"\xFF\x44\x24\x14")                # inc [esp+14] (loaded++)
    x.label("token_advance")
    x.emit(b"\x83\x7C\x24\x10\x00")
    x.branch(b"\x0F\x85", "token_loop")
    x.branch(b"\xE9", "done")

    # ===== legacy：读取 AutoLoad0..31 =====
    x.label("legacy_mode")
    x.emit(b"\x31\xC0")
    x.emit(b"\x89\x84\x24" + struct.pack("<I", ENTRY_COUNT_OFFSET))  # entry_count = 0
    x.emit(b"\x89\x84\x24" + struct.pack("<I", INDEX_OFFSET))        # index = 0

    x.label("legacy_loop")
    x.emit(b"\x83\xBC\x24" + struct.pack("<I", INDEX_OFFSET) + b"\x20")  # cmp index, 32
    x.branch(b"\x0F\x8D", "legacy_match")

    # 构造 section 名 "AutoLoad%d"。
    x.emit(b"\x8D\xBC\x24" + struct.pack("<I", SECTION_BUF_OFFSET))
    x.emit(b"\x31\xC0\xB9\x08\x00\x00\x00\xF3\xAB")
    x.emit(b"\xC7\x84\x24" + struct.pack("<I", SECTION_BUF_OFFSET) + b"\x41\x75\x74\x6F")  # "Auto"
    x.emit(b"\xC7\x84\x24" + struct.pack("<I", SECTION_BUF_OFFSET + 4) + b"\x4C\x6F\x61\x64")  # "Load"
    x.emit(b"\x8B\x84\x24" + struct.pack("<I", INDEX_OFFSET))
    x.emit(b"\x8D\xBC\x24" + struct.pack("<I", SECTION_BUF_OFFSET + 8))
    x.branch(b"\xE8", "itoa_small")

    # 读 Transporter。
    x.emit(b"\x8D\xBC\x24" + struct.pack("<I", TRANSPORTER_BUF_OFFSET))
    x.emit(b"\x31\xC0\xB9\x08\x00\x00\x00\xF3\xAB")
    x.emit(b"\x6A\x20")
    x.emit(b"\x8D\x84\x24" + struct.pack("<I", TRANSPORTER_BUF_OFFSET + 4))  # esp=base-4
    x.emit(b"\x50\x68")
    x.address("empty_string")
    x.emit(b"\x68")
    x.address("key_transporter")
    x.emit(b"\x8D\x84\x24" + struct.pack("<I", SECTION_BUF_OFFSET + 0x10))  # esp=base-16
    x.emit(b"\x50")
    x.emit(b"\x8B\x8C\x24\x20\x00\x00\x00")                                  # esp=base-20
    x.call(common.INI_READ_STRING_VA)
    x.emit(b"\x85\xC0")
    x.branch(b"\x0F\x84", "legacy_match")
    x.emit(b"\x80\xBC\x24" + struct.pack("<I", TRANSPORTER_BUF_OFFSET) + b"\x00")
    x.branch(b"\x0F\x84", "legacy_match")

    # 读 Passenger。
    x.emit(b"\x8D\xBC\x24" + struct.pack("<I", PASSENGER_BUF_OFFSET))
    x.emit(b"\x31\xC0\xB9\x08\x00\x00\x00\xF3\xAB")
    x.emit(b"\x6A\x20")
    x.emit(b"\x8D\x84\x24" + struct.pack("<I", PASSENGER_BUF_OFFSET + 4))
    x.emit(b"\x50\x68")
    x.address("empty_string")
    x.emit(b"\x68")
    x.address("key_passenger")
    x.emit(b"\x8D\x84\x24" + struct.pack("<I", SECTION_BUF_OFFSET + 0x10))
    x.emit(b"\x50")
    x.emit(b"\x8B\x8C\x24\x20\x00\x00\x00")
    x.call(common.INI_READ_STRING_VA)
    x.emit(b"\x85\xC0")
    x.branch(b"\x0F\x84", "legacy_next")
    x.emit(b"\x80\xBC\x24" + struct.pack("<I", PASSENGER_BUF_OFFSET) + b"\x00")
    x.branch(b"\x0F\x84", "legacy_next")

    # 读 Count。
    x.emit(b"\x6A\x00")
    x.emit(b"\x68")
    x.address("key_count")
    x.emit(b"\x8D\x84\x24" + struct.pack("<I", SECTION_BUF_OFFSET + 8))  # esp=base-8
    x.emit(b"\x50")
    x.emit(b"\x8B\x8C\x24\x14\x00\x00\x00")                                 # esp=base-12
    x.call(INI_READ_INTEGER_VA)
    x.emit(b"\x85\xC0")
    x.branch(b"\x0F\x8E", "legacy_next")        # count <= 0 → 不记录
    x.emit(b"\x83\xF8\x20")                      # min(count, 32)
    x.branch(b"\x0F\x8E", "legacy_count_ok")
    x.emit(b"\xB8\x20\x00\x00\x00")

    x.label("legacy_count_ok")
    # entry_ptr = entries + entry_count * 0x44
    x.emit(b"\x8B\x8C\x24" + struct.pack("<I", ENTRY_COUNT_OFFSET))
    x.emit(b"\x6B\xC9" + bytes((ENTRY_SIZE,)))   # imul ecx, ecx, 0x44
    x.emit(b"\x8D\xBC\x24" + struct.pack("<I", ENTRIES_OFFSET))
    x.emit(b"\x01\xCF")                          # add edi, ecx
    # 复制 transporter_buf（32 字节）
    x.emit(b"\x56")
    x.emit(b"\x8D\xB4\x24" + struct.pack("<I", TRANSPORTER_BUF_OFFSET + 4))  # esp=base-4
    x.emit(b"\xB9\x08\x00\x00\x00\xF3\xA5")
    x.emit(b"\x5E")
    # 复制 passenger_buf（32 字节）
    x.emit(b"\x56")
    x.emit(b"\x8D\xB4\x24" + struct.pack("<I", PASSENGER_BUF_OFFSET + 4))
    x.emit(b"\xB9\x08\x00\x00\x00\xF3\xA5")
    x.emit(b"\x5E")
    # 写 count 到 entry+0x40
    x.emit(b"\x89\x07")                          # mov [edi], eax
    x.emit(b"\xFF\x84\x24" + struct.pack("<I", ENTRY_COUNT_OFFSET))  # entry_count++

    x.label("legacy_next")
    x.emit(b"\xFF\x84\x24" + struct.pack("<I", INDEX_OFFSET))        # index++
    x.branch(b"\xE9", "legacy_loop")

    # ===== legacy：匹配 transporter 并装载 =====
    x.label("legacy_match")
    x.emit(b"\x31\xC0")
    x.emit(b"\x89\x84\x24" + struct.pack("<I", INDEX_OFFSET))        # entry_index = 0

    x.label("legacy_match_loop")
    x.emit(b"\x8B\x84\x24" + struct.pack("<I", INDEX_OFFSET))
    x.emit(b"\x3B\x84\x24" + struct.pack("<I", ENTRY_COUNT_OFFSET))
    x.branch(b"\x0F\x8D", "done")
    x.emit(b"\x8B\xC8\x6B\xC9" + bytes((ENTRY_SIZE,)))               # ecx = entry_index * 0x44
    x.emit(b"\x8D\xBC\x24" + struct.pack("<I", ENTRIES_OFFSET))
    x.emit(b"\x01\xCF")                                               # edi = entry_ptr
    # 比较 transporter == type->ID
    x.emit(b"\x8B\x44\x24\x04\x83\xC0" + bytes((common.TYPE_ID_OFFSET,)))
    x.emit(b"\x50\x57")                                               # push type->ID; push entry->transporter
    x.branch(b"\xE8", "ascii_ieq")
    x.emit(b"\x83\xC4\x08\x84\xC0")
    x.branch(b"\x0F\x84", "legacy_match_next")
    # 匹配：暂存 entry_ptr，读 count。
    x.emit(b"\x89\x7C\x24\x18")                                       # [esp+18] = entry_ptr
    x.emit(b"\x8B\x47" + bytes((ENTRY_SIZE - 4,)))                    # eax = entry->count (+0x40)
    x.emit(b"\x89\x84\x24" + struct.pack("<I", LOAD_COUNT_OFFSET))    # load_count = count
    x.emit(b"\xC7\x84\x24" + struct.pack("<I", LOAD_INDEX_OFFSET) + b"\x00\x00\x00\x00")  # load_index = 0

    x.label("legacy_load_loop")
    x.emit(b"\x8B\x84\x24" + struct.pack("<I", LOAD_INDEX_OFFSET))
    x.emit(b"\x3B\x84\x24" + struct.pack("<I", LOAD_COUNT_OFFSET))
    x.branch(b"\x0F\x8D", "done")
    x.emit(b"\x8B\x7C\x24\x18")                                       # edi = entry_ptr
    x.emit(b"\x8D\x77\x20")                                           # esi = entry->passenger (+0x20)
    x.branch(b"\xE8", "find_type_by_id")
    x.emit(b"\x85\xC0")
    x.branch(b"\x0F\x84", "done")
    x.branch(b"\xE8", "do_create")
    x.emit(b"\x85\xC0")
    x.branch(b"\x0F\x84", "done")
    x.emit(b"\xFF\x84\x24" + struct.pack("<I", LOAD_INDEX_OFFSET))    # load_index++
    x.branch(b"\xE9", "legacy_load_loop")

    x.label("legacy_match_next")
    x.emit(b"\xFF\x84\x24" + struct.pack("<I", INDEX_OFFSET))         # entry_index++
    x.branch(b"\xE9", "legacy_match_loop")

    # ===== 退出 =====
    x.label("done")
    x.emit(b"\x81\xC4" + struct.pack("<I", LOCAL_SIZE2) + b"\x61\x9D")
    x.jump(common.HOOK_RETURN_VA)

    # ===== ascii_ieq（大小写不敏感比较） =====
    x.label("ascii_ieq")
    x.emit(b"\x56\x8B\x44\x24\x08\x8B\x54\x24\x0C")
    x.label("ieq_loop")
    x.emit(b"\x8A\x08\x8A\x32\x80\xF9\x41")
    x.branch(b"\x0F\x82", "ieq_a_done")
    x.emit(b"\x80\xF9\x5A")
    x.branch(b"\x0F\x87", "ieq_a_done")
    x.emit(b"\x80\xC9\x20")
    x.label("ieq_a_done")
    x.emit(b"\x80\xFE\x41")
    x.branch(b"\x0F\x82", "ieq_b_done")
    x.emit(b"\x80\xFE\x5A")
    x.branch(b"\x0F\x87", "ieq_b_done")
    x.emit(b"\x80\xCE\x20")
    x.label("ieq_b_done")
    x.emit(b"\x38\xF1")
    x.branch(b"\x0F\x85", "ieq_false")
    x.emit(b"\x84\xC9")
    x.branch(b"\x0F\x84", "ieq_true")
    x.emit(b"\x40\x42")
    x.branch(b"\xE9", "ieq_loop")
    x.label("ieq_false")
    x.emit(b"\x31\xC0\x5E\xC3")
    x.label("ieq_true")
    x.emit(b"\xB0\x01\x5E\xC3")

    # ===== find_type_by_id（esi = ID → eax = InfantryTypeClass* 或 0） =====
    x.label("find_type_by_id")
    x.emit(b"\x8B\x1D" + struct.pack("<I", common.INFANTRY_TYPE_ARRAY_VA + 4))
    x.emit(b"\x85\xDB")
    x.branch(b"\x0F\x84", "ft_not_found")
    x.emit(b"\x8B\x2D" + struct.pack("<I", common.INFANTRY_TYPE_ARRAY_VA + 0x10))
    x.emit(b"\x85\xED")
    x.branch(b"\x0F\x8E", "ft_not_found")
    x.emit(b"\x31\xD2")
    x.label("ft_loop")
    x.emit(b"\x8B\x04\x93\x85\xC0")
    x.branch(b"\x0F\x84", "ft_next")
    x.emit(b"\x52\x56")                                # push edx; push esi
    x.emit(b"\x8D\x48" + bytes((common.TYPE_ID_OFFSET,)) + b"\x51")  # lea ecx,[eax+24]; push ecx
    x.branch(b"\xE8", "ascii_ieq")
    x.emit(b"\x83\xC4\x08\x5A\x84\xC0")
    x.branch(b"\x0F\x85", "ft_found")
    x.label("ft_next")
    x.emit(b"\x42\x39\xEA")
    x.branch(b"\x0F\x8C", "ft_loop")
    x.label("ft_not_found")
    x.emit(b"\x31\xC0\xC3")
    x.label("ft_found")
    x.emit(b"\x8B\x04\x93\xC3")                        # mov eax,[ebx+edx*4]; ret

    # ===== do_create（eax = passenger_type → eax = 1/0） =====
    x.label("do_create")
    x.emit(b"\x89\xC7")                                # mov edi, eax
    # CreateObject(owner)
    x.emit(b"\x8B\x07\x8B\x80" + struct.pack("<I", common.CREATE_OBJECT_SLOT))
    x.emit(b"\x8B\xCF\xFF\x74\x24\x0C\xFF\xD0")
    x.emit(b"\x85\xC0")
    x.branch(b"\x0F\x84", "dc_fail")
    x.emit(b"\x89\x44\x24\x20")                        # [esp+20] = passenger
    # SetLocation(transport->Location)
    x.emit(b"\x8B\xC8\x8B\x00\x8B\x80" + struct.pack("<I", common.SET_LOCATION_SLOT))
    x.emit(b"\x8B\x54\x24\x04")
    x.emit(b"\xFF\xB2\xA4\x00\x00\x00")                # push Z
    x.emit(b"\xFF\xB2\xA0\x00\x00\x00")                # push Y
    x.emit(b"\xFF\xB2\x9C\x00\x00\x00")                # push X
    x.emit(b"\xFF\xD0")
    # Remove()
    x.emit(b"\x8B\x4C\x24\x20\x8B\x01\x8B\x80" + struct.pack("<I", common.REMOVE_SLOT))
    x.emit(b"\xFF\xD0")
    # OpenTopped 通知
    x.emit(b"\x8B\x44\x24\x08\x80\xB8" + struct.pack("<I", common.OPEN_TOPPED_OFFSET) + b"\x00")
    x.branch(b"\x0F\x84", "dc_skip_open")
    x.emit(b"\x8B\x4C\x24\x04\xFF\x74\x24\x20")
    x.call(common.ENTERED_OPEN_TOPPED_VA)
    x.label("dc_skip_open")
    # Transporter = transport
    x.emit(b"\x8B\x44\x24\x20\x8B\x54\x24\x04")
    x.emit(b"\x89\x90" + struct.pack("<I", common.TRANSPORTER_OFFSET))
    # AddPassenger(passenger)
    x.emit(b"\x8B\x44\x24\x20\x8B\x4C\x24\x04")
    x.emit(b"\x8D\x89" + struct.pack("<I", common.PASSENGERS_OFFSET))
    x.emit(b"\x50")
    x.call(common.PASSENGERS_ADD_VA)
    x.emit(b"\xB8\x01\x00\x00\x00\xC3")                # eax = 1; ret
    x.label("dc_fail")
    x.emit(b"\x31\xC0\xC3")                            # eax = 0; ret

    # ===== itoa_small（eax = 0..31 → 追加到 edi） =====
    x.label("itoa_small")
    x.emit(b"\x83\xF8\x0A")                            # cmp eax, 10
    x.branch(b"\x0F\x82", "it_single")
    x.emit(b"\x31\xD2\xB9\x0A\x00\x00\x00\xF7\xF1")    # div 10 → eax=十位, edx=个位
    x.emit(b"\x04\x30\x88\x07\x80\xC2\x30\x88\x57\x01")
    x.emit(b"\xC6\x47\x02\x00\x83\xC7\x02\xC3")
    x.label("it_single")
    x.emit(b"\x04\x30\x88\x07\xC6\x47\x01\x00\x83\xC7\x01\xC3")

    # ===== 数据 =====
    x.label("key_autoload")
    x.emit(b"AutoLoad\0")
    x.label("key_autoloadinf")
    x.emit(b"AutoLoadInf\0")
    x.label("key_transporter")
    x.emit(b"Transporter\0")
    x.label("key_passenger")
    x.emit(b"Passenger\0")
    x.label("key_count")
    x.emit(b"Count\0")
    x.label("empty_string")
    x.emit(b"\0")
    for label, value in (("str_yes", b"yes\0"), ("str_true", b"true\0"),
                         ("str_on", b"on\0"), ("str_one", b"1\0")):
        x.label(label)
        x.emit(value)

    stub, labels = x.finish()
    return (stub, labels) if with_metadata else stub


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
        raise ValueError("output .aloi2 header validation failed")

    hook = bytes(output[info["hook_offset"]:info["hook_offset"] + 5])
    if hook[0] != 0xE9:
        raise ValueError("output hook is not a near JMP")
    if HOOK_VA + 5 + struct.unpack_from("<i", hook, 1)[0] != info["new_va"]:
        raise ValueError("output hook target validation failed")
    stub = bytes(output[info["new_raw"]:info["new_raw"] + info["stub_size"]])
    for key in (b"AutoLoad\0", b"AutoLoadInf\0", b"Transporter\0",
                b"Passenger\0", b"Count\0"):
        if key not in stub:
            raise ValueError("output INI autoload payload missing key: %r" % key)
    if stub != info["stub"]:
        raise ValueError("output INI autoload payload validation failed")
    for target in (common.COMPLETED_PRODUCTION_VA, common.INI_READ_STRING_VA,
                   INI_READ_INTEGER_VA, common.ENTERED_OPEN_TOPPED_VA,
                   common.PASSENGERS_ADD_VA):
        if not any(stub[index] == 0xE8 and
                   info["new_va"] + index + 5 + struct.unpack_from("<i", stub, index + 1)[0] == target
                   for index in range(len(stub) - 4)):
            raise ValueError("required payload call missing: 0x%08X" % target)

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
        raise ValueError("PE headers have no empty slot for .aloi2")

    last_virtual_end = 0
    last_raw_end = 0
    for index in range(section_count):
        header = section_table + index * 40
        if bytes(data[header:header + 8]) == SECTION_NAME:
            raise ValueError("input already contains .aloi2")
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
    stub = build_stub2(new_va)
    virtual_size = len(stub)
    raw_size = common.align(virtual_size, file_alignment)
    if virtual_size > 0x2000:
        raise ValueError("INI payload unexpectedly exceeds two pages")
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
    print("mode: INI type-section AutoLoad/AutoLoadInf + legacy AutoLoadN")
    print("created:", OUTPUT)


if __name__ == "__main__":
    main()
