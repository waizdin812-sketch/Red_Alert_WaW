from __future__ import print_function

import hashlib
import importlib.util
import os
import struct

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", ".."))
SOURCE = os.path.join(ROOT, "gamemd_357_jump.exe")
OUTPUT = os.environ.get(
    "INI_AUTOLOAD_LOG_OUTPUT", os.path.join(ROOT, "gamemd_357_jump_autoload_log.exe"))
EXPECTED_SOURCE_SHA256 = "d33a5271b0b79ef6b3ff8160458e23e9a4346e075811970695497c12700c4e8f"
EXPECTED_TIMESTAMP = 0x3BDF544E
EXPECTED_HOOK = bytes.fromhex("E8 50 EB FC FF")
SECTION_NAME = b".alolog\0"
SECTION_CHARACTERISTICS = 0xE0000020
HOOK_VA = 0x004FB64B

COMMON_PATH = os.path.join(os.path.dirname(__file__), "patch_bfrt_autoload.py")
spec = importlib.util.spec_from_file_location("autoload_log_common", COMMON_PATH)
common = importlib.util.module_from_spec(spec)
spec.loader.exec_module(common)

# gamemd_357_jump.exe 没有导入 CRT，日志只能走 Win32 API。
# 以下地址是这些函数在 exe 导入地址表（IAT）中的槽位 VA，
# 通过 `call dword ptr [imm32]` 间接调用。
CREATE_FILE_A_IAT = 0x007E11BC
WRITE_FILE_IAT = 0x007E11A0
SET_FILE_POINTER_IAT = 0x007E11C0
CLOSE_HANDLE_IAT = 0x007E11E0
WSPRINTF_A_IAT = 0x007E14B0


class X86Log(common.X86):
    """在 common.X86 基础上新增通过 IAT 槽间接调用 Win32 API 的能力。"""

    def call_iat(self, va):
        # call dword ptr [imm32]
        self.emit(b"\xFF\x15" + struct.pack("<I", va))


def build_stub_log(stub_va, with_metadata=False):
    x = X86Log(stub_va)

    # 与 common.build_stub 相同的入口：保护现场 + 分配局部栈。
    # Replay the overwritten production call first.  The successful BFRT
    # patch uses this order; only afterwards is entry ESI safe to inspect.
    x.emit(b"\x8B\xCB")
    x.call(common.COMPLETED_PRODUCTION_VA)

    # Preserve the post-production state while the optional payload/logging
    # operation runs.
    x.emit(b"\x9C\x60\x81\xEC" + struct.pack("<I", common.LOCAL_SIZE))

    # +00 transport, +04 type, +08 owner, +0C ini, +10 next token,
    # +14 loaded, +18 passenger type, +1C passenger, +20 bool, +40 list.
    x.emit(b"\x85\xF6")
    x.branch(b"\x0F\x84", "done")
    x.emit(b"\x89\x34\x24\x8B\x06\x8B\xCE")
    x.emit(b"\xFF\x90\x84\x00\x00\x00")
    x.emit(b"\x85\xC0")
    x.branch(b"\x0F\x84", "done")
    x.emit(b"\x89\x44\x24\x04")
    x.emit(b"\x8B\x34\x24\x8B\x86" + struct.pack("<I", common.OWNER_OFFSET))
    x.emit(b"\x85\xC0")
    x.branch(b"\x0F\x84", "done")
    x.emit(b"\x89\x44\x24\x08")
    x.emit(b"\xA1" + struct.pack("<I", common.RULES_INI_POINTER_VA))
    x.emit(b"\x85\xC0")
    x.branch(b"\x0F\x84", "done")
    x.emit(b"\x81\x38" + struct.pack("<I", common.CCINI_VTABLE_VA))
    x.branch(b"\x0F\x85", "done")
    x.emit(b"\x89\x44\x24\x0C")

    # Read [type] AutoLoad.
    x.emit(b"\x8D\x7C\x24\x20\x31\xC0\xB9" +
           struct.pack("<I", common.AUTOLOAD_BUFFER_SIZE // 4) + b"\xF3\xAB")
    x.emit(b"\x68" + struct.pack("<I", common.AUTOLOAD_BUFFER_SIZE))
    x.emit(b"\x8D\x44\x24\x24\x50\x68")
    x.address("empty_string")
    x.emit(b"\x68")
    x.address("key_autoload")
    x.emit(b"\x8B\x44\x24\x14\x83\xC0" + bytes((common.TYPE_ID_OFFSET,)) + b"\x50")
    # Five arguments are pushed above; the saved Rules INI is local +0x0C,
    # therefore it is at [esp+0x20] at the call site.
    x.emit(b"\x8B\x4C\x24\x20")
    x.call(common.INI_READ_STRING_VA)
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

    # ===== 日志：确认 AutoLoad=yes 已被识别 =====
    x.label("enabled")
    x.emit(b"\xBE")                       # mov esi, imm32
    x.address("str_enabled")
    x.branch(b"\xE8", "log_write_cstr")

    # Read [type] AutoLoadInf.
    x.emit(b"\x8D\x7C\x24\x40\x31\xC0\xB9" +
           struct.pack("<I", common.PASSENGER_BUFFER_SIZE // 4) + b"\xF3\xAB")
    x.emit(b"\x68" + struct.pack("<I", common.PASSENGER_BUFFER_SIZE))
    x.emit(b"\x8D\x84\x24\x44\x00\x00\x00\x50\x68")
    x.address("empty_string")
    x.emit(b"\x68")
    x.address("key_autoloadinf")
    x.emit(b"\x8B\x44\x24\x14\x83\xC0" + bytes((common.TYPE_ID_OFFSET,)) + b"\x50")
    # Same stack mapping as the AutoLoad read above.
    x.emit(b"\x8B\x4C\x24\x20")
    x.call(common.INI_READ_STRING_VA)
    x.emit(b"\x85\xC0")
    x.branch(b"\x0F\x84", "done")
    x.emit(b"\x80\x7C\x24\x40\x00")
    x.branch(b"\x0F\x84", "done")
    x.emit(b"\xC7\x44\x24\x14\x00\x00\x00\x00")
    x.emit(b"\x8D\x44\x24\x40\x89\x44\x24\x10")

    # Split comma-separated tokens in-place and trim spaces/tabs.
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

    # Find matching InfantryTypeClass ID.
    x.emit(b"\x8B\x1D" + struct.pack("<I", common.INFANTRY_TYPE_ARRAY_VA + 4))
    x.emit(b"\x8B\x2D" + struct.pack("<I", common.INFANTRY_TYPE_ARRAY_VA + 0x10))
    x.emit(b"\x85\xDB")
    x.branch(b"\x0F\x84", "token_advance")
    x.emit(b"\x85\xED")
    x.branch(b"\x0F\x8E", "token_advance")
    x.emit(b"\x31\xD2")
    x.label("find_type")
    x.emit(b"\x8B\x04\x93\x85\xC0")
    x.branch(b"\x0F\x84", "next_type")
    x.emit(b"\x89\x44\x24\x18\x52")
    x.emit(b"\x8D\x48" + bytes((common.TYPE_ID_OFFSET,)) + b"\x57\x51")
    x.branch(b"\xE8", "ascii_ieq")
    x.emit(b"\x83\xC4\x08\x5A\x84\xC0")
    x.branch(b"\x0F\x85", "type_found")
    x.label("next_type")
    x.emit(b"\x42\x39\xEA")
    x.branch(b"\x0F\x8C", "find_type")
    x.branch(b"\xE9", "token_advance")

    x.label("type_found")
    x.emit(b"\x8B\x44\x24\x18\x8B\x34\x24")
    x.emit(b"\x83\x7C\x24\x14" + bytes((common.MAX_LOADED,)))
    x.branch(b"\x0F\x8D", "done")

    # Create, remove from map, and attach using proven native APIs.
    x.emit(b"\x8B\x6C\x24\x18\x8B\x45\x00\x8B\xCD")
    x.emit(b"\xFF\x74\x24\x08\xFF\x90" + struct.pack("<I", common.CREATE_OBJECT_SLOT))
    x.emit(b"\x85\xC0")
    x.branch(b"\x0F\x84", "done")
    x.emit(b"\x89\x44\x24\x1C\x8B\x10\x8B\xC8")
    x.emit(b"\x8B\x34\x24\x8D\x86" + struct.pack("<I", common.LOCATION_OFFSET) + b"\x50")
    x.emit(b"\xFF\x92" + struct.pack("<I", common.SET_LOCATION_SLOT))
    x.emit(b"\x8B\x44\x24\x1C\x8B\x10\x8B\xC8")
    x.emit(b"\xFF\x92" + struct.pack("<I", common.REMOVE_SLOT))
    x.emit(b"\x8B\x7C\x24\x04\x80\xBF" +
           struct.pack("<I", common.OPEN_TOPPED_OFFSET) + b"\x00")
    x.branch(b"\x0F\x84", "not_open_topped")
    x.emit(b"\x8B\x34\x24\xFF\x74\x24\x1C\x8B\xCE")
    x.call(common.ENTERED_OPEN_TOPPED_VA)
    x.label("not_open_topped")
    x.emit(b"\x8B\x34\x24\x8B\x44\x24\x1C")
    x.emit(b"\x89\xB0" + struct.pack("<I", common.TRANSPORTER_OFFSET))
    x.emit(b"\x50\x8D\x8E" + struct.pack("<I", common.PASSENGERS_OFFSET))
    x.call(common.PASSENGERS_ADD_VA)
    x.emit(b"\xFF\x44\x24\x14")
    x.label("token_advance")
    x.emit(b"\x83\x7C\x24\x10\x00")
    x.branch(b"\x0F\x85", "token_loop")
    x.branch(b"\xE9", "log_loaded")

    # ===== 日志：记录最终装载数量 =====
    x.label("log_loaded")
    # wsprintfA(buf, fmt, loaded)
    x.emit(b"\x8D\x7C\x24\x40")                 # lea edi, [esp+0x40]  (buf)
    x.emit(b"\x8B\x44\x24\x14")                 # mov eax, [esp+0x14]  (loaded)
    x.emit(b"\x50")                             # push loaded
    x.emit(b"\x68")                             # push fmt
    x.address("fmt_loaded")
    x.emit(b"\x57")                             # push buf
    x.call_iat(WSPRINTF_A_IAT)
    x.emit(b"\x83\xC4\x0C")                     # add esp, 12  (cdecl)
    x.emit(b"\x89\xFE")                         # mov esi, edi
    x.branch(b"\xE8", "log_write_cstr")
    x.branch(b"\xE9", "done")

    # ===== 退出 =====
    x.label("done")
    x.emit(b"\x81\xC4" + struct.pack("<I", common.LOCAL_SIZE) + b"\x61\x9D")
    x.jump(common.HOOK_RETURN_VA)

    # ===== ascii_ieq（大小写不敏感比较） =====
    x.label("ascii_ieq")
    x.emit(b"\x56\x8B\x44\x24\x08\x8B\x54\x24\x0C")
    x.label("ieq_loop")
    # EDX remains the right-hand string pointer for the whole comparison.
    # Loading the byte into DH corrupts that pointer; CH is scratch instead.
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

    # ===== log_write_cstr（esi = 0 结尾字符串，追加写入日志文件） =====
    # 保存 ebx，因为主流程 done 处依赖 ebx = FactoryClass*（this）。
    x.label("log_write_cstr")
    x.emit(b"\x53")                             # push ebx

    # strlen(esi) -> edx
    x.emit(b"\x89\xF7")                         # mov edi, esi
    x.emit(b"\x31\xC0")                         # xor eax, eax
    x.emit(b"\x83\xC9\xFF")                     # or ecx, -1
    x.emit(b"\xF2\xAE")                         # repne scasb
    x.emit(b"\xF7\xD1")                         # not ecx
    x.emit(b"\x49")                             # dec ecx
    x.emit(b"\x89\xCA")                         # mov edx, ecx  (len)

    # CreateFileA(name, GENERIC_WRITE, 0, NULL, OPEN_ALWAYS, FILE_ATTRIBUTE_NORMAL, NULL)
    x.emit(b"\x6A\x00")                         # hTemplateFile = NULL
    x.emit(b"\x68\x80\x00\x00\x00")             # FILE_ATTRIBUTE_NORMAL
    x.emit(b"\x6A\x04")                         # OPEN_ALWAYS
    x.emit(b"\x6A\x00")                         # lpSecurityAttributes = NULL
    x.emit(b"\x6A\x00")                         # dwShareMode = 0
    x.emit(b"\x68\x00\x00\x00\x40")             # GENERIC_WRITE
    x.emit(b"\x68")                             # lpFileName
    x.address("logfile_name")
    x.call_iat(CREATE_FILE_A_IAT)
    x.emit(b"\x83\xF8\xFF")                     # cmp eax, -1 (INVALID_HANDLE_VALUE)
    x.branch(b"\x0F\x84", "log_done_pop")
    x.emit(b"\x89\xC3")                         # mov ebx, eax  (handle)

    # SetFilePointer(handle, 0, NULL, FILE_END)
    x.emit(b"\x6A\x02")                         # FILE_END
    x.emit(b"\x6A\x00")                         # lpDistanceToMoveHigh = NULL
    x.emit(b"\x6A\x00")                         # distance low = 0
    x.emit(b"\x53")                             # handle
    x.call_iat(SET_FILE_POINTER_IAT)

    # WriteFile(handle, buf, len, &written, NULL)
    x.emit(b"\x83\xEC\x04")                     # sub esp,4  (written 槽)
    x.emit(b"\x6A\x00")                         # lpOverlapped = NULL
    x.emit(b"\x8D\x44\x24\x04")                 # lea eax,[esp+4]  (&written)
    x.emit(b"\x50")                             # push &written
    x.emit(b"\x52")                             # push len
    x.emit(b"\x56")                             # push buf
    x.emit(b"\x53")                             # push handle
    x.call_iat(WRITE_FILE_IAT)
    x.emit(b"\x83\xC4\x04")                     # add esp,4  (清理 written 槽)

    # CloseHandle(handle)
    x.emit(b"\x53")                             # push handle
    x.call_iat(CLOSE_HANDLE_IAT)

    x.label("log_done_pop")
    x.emit(b"\x5B\xC3")                         # pop ebx; ret

    # ===== 数据 =====
    x.label("key_autoload")
    x.emit(b"AutoLoad\0")
    x.label("key_autoloadinf")
    x.emit(b"AutoLoadInf\0")
    x.label("empty_string")
    x.emit(b"\0")
    for label, value in (("str_yes", b"yes\0"), ("str_true", b"true\0"),
                         ("str_on", b"on\0"), ("str_one", b"1\0")):
        x.label(label)
        x.emit(value)
    x.label("logfile_name")
    x.emit(b"small_ares_hook.log\0")
    x.label("str_enabled")
    x.emit(b"[SmallAres] AutoLoad enabled\r\n\0")
    x.label("fmt_loaded")
    x.emit(b"[SmallAres] AutoLoad loaded=%d\r\n\0")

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
        raise ValueError("output .alolog header validation failed")

    hook = bytes(output[info["hook_offset"]:info["hook_offset"] + 5])
    if hook[0] != 0xE9:
        raise ValueError("output hook is not a near JMP")
    if HOOK_VA + 5 + struct.unpack_from("<i", hook, 1)[0] != info["new_va"]:
        raise ValueError("output hook target validation failed")
    stub = bytes(output[info["new_raw"]:info["new_raw"] + info["stub_size"]])
    if stub != info["stub"]:
        raise ValueError("output INI autoload payload validation failed")
    for key in (b"AutoLoad\0", b"AutoLoadInf\0", b"small_ares_hook.log\0"):
        if key not in stub:
            raise ValueError("output INI autoload payload missing key: %r" % key)
    for target in (common.COMPLETED_PRODUCTION_VA, common.INI_READ_STRING_VA,
                   common.ENTERED_OPEN_TOPPED_VA, common.PASSENGERS_ADD_VA):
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
        raise ValueError("PE headers have no empty slot for .alolog")

    last_virtual_end = 0
    last_raw_end = 0
    for index in range(section_count):
        header = section_table + index * 40
        if bytes(data[header:header + 8]) == SECTION_NAME:
            raise ValueError("input already contains .alolog")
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
    stub = build_stub_log(new_va)
    virtual_size = len(stub)
    raw_size = common.align(virtual_size, file_alignment)
    if virtual_size > 0x2000:
        raise ValueError("INI log payload unexpectedly exceeds two pages")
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
    print("mode: type-section AutoLoad/AutoLoadInf + small_ares_hook.log")
    print("created:", OUTPUT)


if __name__ == "__main__":
    main()
