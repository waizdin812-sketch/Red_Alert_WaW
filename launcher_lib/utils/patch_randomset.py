"""Emit the deterministic match-RNG bootstrap used by the combined EXE.

The payload deliberately uses only APIs already imported by gamemd.exe.  It
resolves GetPrivateProfileStringA through kernel32's existing LoadLibraryA /
GetProcAddress imports, builds an executable-relative spawn.ini path, and
overrides both engine seed globals before InitRandom reaches either mode
branch.  No C runtime or extra imports are introduced.
"""
from __future__ import print_function

import struct


HOOK_VA = 0x0052FC28
HOOK_CONTINUE_VA = 0x0052FC2D
EXPECTED_HOOK = bytes.fromhex("68 00 66 82 00")

GAME_SEED_VA = 0x00A8ED94
GAME_SEED_OVERRIDE_VA = 0x00A8ED98

# gamemd_359.exe's KERNEL32 import table starts at 0x007E10D0.  These are
# stable IAT slots, verified against the target image's import list.
IAT_LOAD_LIBRARY_A = 0x007E1220
IAT_GET_PROC_ADDRESS = 0x007E1250
IAT_GET_MODULE_FILE_NAME_A = 0x007E11A8

LOCAL_SIZE = 0x240
PATH_OFFSET = 0x04
ENABLED_OFFSET = 0x110
SEED_OFFSET = 0x130
PROFILE_FN_OFFSET = 0x00

SECTION_NAME = b".rsrng\0\0"
SECTION_CHARACTERISTICS = 0xE0000020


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

    def iat_call(self, va):
        self.emit(b"\xFF\x15" + struct.pack("<I", va))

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


def _emit_profile_call(x, key_label, default_label, buffer_offset, size):
    """Push GetPrivateProfileStringA args; the caller invokes [esp]."""
    # stdcall receives the first parameter at [ESP+4], so push the six
    # arguments from right to left: file, size, buffer, default, key, section.
    x.emit(b"\x8D\x84\x24" + struct.pack("<I", PATH_OFFSET) + b"\x50")
    x.emit(b"\x68" + struct.pack("<I", size))
    # Two arguments are already pushed when the output buffer address is
    # formed, so compensate for the 8 bytes below the local frame.
    x.emit(b"\x8D\x84\x24" + struct.pack("<I", buffer_offset + 0x08) + b"\x50")
    x.emit(b"\x68")
    x.address(default_label)
    x.emit(b"\x68")
    x.address(key_label)
    x.emit(b"\x68")
    x.address("settings")
    # Six stdcall arguments are now above the local function pointer.
    x.emit(b"\xFF\x54\x24" + bytes((PROFILE_FN_OFFSET + 0x18,)))


def build_stub(stub_va):
    x = X86(stub_va)

    # Preserve the exact machine state at the InitRandom entry.  The original
    # five-byte instruction is emitted after the payload and then execution
    # resumes at 0x52FC2D.
    x.emit(b"\x9C\x60\x81\xEC" + struct.pack("<I", LOCAL_SIZE))
    x.emit(b"\xC7\x05")
    x.address("status")
    x.emit(struct.pack("<I", 1))

    # GetModuleFileNameA(NULL, local.path, MAX_PATH).
    x.emit(b"\x68\x00\x01\x00\x00")
    # The size argument is already on the stack.  Compensate for it so the
    # API writes at local.path instead of local.profile_fn.  Overlapping those
    # fields corrupts the beginning of the absolute INI path when the resolved
    # function pointer is stored below.
    x.emit(b"\x8D\x84\x24" + struct.pack("<I", PATH_OFFSET + 0x04) + b"\x50")
    x.emit(b"\x6A\x00")
    x.iat_call(IAT_GET_MODULE_FILE_NAME_A)
    x.emit(b"\x85\xC0")
    x.branch(b"\x0F\x84", "done")
    x.emit(b"\xC7\x05")
    x.address("status")
    x.emit(struct.pack("<I", 2))

    # Locate the final path separator and replace the executable basename with
    # spawn.ini.  The game is launched from its own directory in production,
    # but using the module path avoids Win32 profile API's bare-name search.
    x.emit(b"\x8D\xB4\x24" + struct.pack("<I", PATH_OFFSET))  # ESI = path
    x.emit(b"\x89\xF7")  # EDI = scan cursor
    x.label("find_end")
    x.emit(b"\x80\x3F\x00")
    x.branch(b"\x0F\x84", "path_end")
    x.emit(b"\x47")
    x.branch(b"\xE9", "find_end")
    x.label("path_end")
    x.emit(b"\x4F")
    x.label("find_slash")
    x.emit(b"\x80\x3F\x5C")
    x.branch(b"\x0F\x84", "slash_found")
    x.emit(b"\x80\x3F\x2F")
    x.branch(b"\x0F\x84", "slash_found")
    x.emit(b"\x4F")
    x.branch(b"\xE9", "find_slash")
    x.label("slash_found")
    x.emit(b"\x47")
    x.emit(b"\xC7\x07" + struct.pack("<I", 0x77617073))  # "spaw"
    x.emit(b"\xC7\x47\x04" + struct.pack("<I", 0x6E692E6E))  # "n.in"
    x.emit(b"\xC6\x47\x08\x69\xC6\x47\x09\x00")  # "i\\0"

    # Resolve GetPrivateProfileStringA once for this process.
    x.emit(b"\x68")
    x.address("kernel32")
    x.iat_call(IAT_LOAD_LIBRARY_A)
    x.emit(b"\x68")
    x.address("get_profile")
    x.emit(b"\x50")
    x.iat_call(IAT_GET_PROC_ADDRESS)
    x.emit(b"\x89\x84\x24" + struct.pack("<I", PROFILE_FN_OFFSET) + b"\x85\xC0")
    x.branch(b"\x0F\x84", "done")
    x.emit(b"\xC7\x05")
    x.address("status")
    x.emit(struct.pack("<I", 3))

    # Read DeterministicRNG.  The production launcher emits Yes/No, so a
    # compact case-insensitive yes check is sufficient and avoids CRT code.
    _emit_profile_call(x, "key_enabled", "default_no", ENABLED_OFFSET, 0x20)
    x.emit(b"\x85\xC0")
    x.branch(b"\x0F\x84", "done")
    x.emit(b"\x8D\xB4\x24" + struct.pack("<I", ENABLED_OFFSET))
    for index, char in enumerate((ord("y"), ord("e"), ord("s"))):
        x.emit(b"\x8A\x06")
        x.emit(b"\x0C\x20")
        x.emit(b"\x3C" + bytes((char,)))
        x.branch(b"\x0F\x85", "done")
        if index != 2:
            x.emit(b"\x46")
    x.emit(b"\xC7\x05")
    x.address("status")
    x.emit(struct.pack("<I", 4))

    # Read DeterministicRNGSeed, falling back to the normal launcher Seed.
    _emit_profile_call(x, "key_deterministic_seed", "empty", SEED_OFFSET, 0x40)
    x.emit(b"\x85\xC0")
    x.branch(b"\x0F\x85", "parse_seed")
    _emit_profile_call(x, "key_seed", "empty", SEED_OFFSET, 0x40)
    x.emit(b"\x85\xC0")
    x.branch(b"\x0F\x84", "done")

    x.label("parse_seed")
    x.emit(b"\x31\xC0\x8D\xB4\x24" + struct.pack("<I", SEED_OFFSET))
    x.label("seed_digit")
    x.emit(b"\x0F\xB6\x0E\x80\xF9\x30")
    x.branch(b"\x0F\x82", "seed_ready")
    x.emit(b"\x80\xF9\x39")
    x.branch(b"\x0F\x87", "seed_ready")
    x.emit(b"\x83\xE9\x30\x6B\xC0\x0A\x03\xC1\x46")
    x.branch(b"\xE9", "seed_digit")
    x.label("seed_ready")
    x.emit(b"\x85\xC0")
    x.branch(b"\x0F\x85", "write_seed")
    x.emit(b"\xB8\x01\x00\x00\x00")
    x.label("write_seed")
    x.emit(b"\xA3" + struct.pack("<I", GAME_SEED_VA))
    x.emit(b"\xA3" + struct.pack("<I", GAME_SEED_OVERRIDE_VA))
    x.emit(b"\xA3")
    x.address("last_seed")
    x.emit(b"\xC7\x05")
    x.address("status")
    x.emit(struct.pack("<I", 5))

    x.label("done")
    x.emit(b"\x81\xC4" + struct.pack("<I", LOCAL_SIZE) + b"\x61\x9D")
    x.emit(EXPECTED_HOOK)
    x.jump(HOOK_CONTINUE_VA)

    x.label("settings")
    x.emit(b"Settings\0")
    x.label("key_enabled")
    x.emit(b"DeterministicRNG\0")
    x.label("key_deterministic_seed")
    x.emit(b"DeterministicRNGSeed\0")
    x.label("key_seed")
    x.emit(b"Seed\0")
    x.label("default_no")
    x.emit(b"No\0")
    x.label("empty")
    x.emit(b"\0")
    x.label("kernel32")
    x.emit(b"kernel32.dll\0")
    x.label("get_profile")
    x.emit(b"GetPrivateProfileStringA\0")
    x.emit(b"RSRNGSTAT")
    x.label("status")
    x.emit(b"\0\0\0\0")
    x.label("last_seed")
    x.emit(b"\0\0\0\0")
    return x.finish()
