"""Skip the null TemporalClass::Fire call made by a CLEG passenger in an IFV."""
import struct
from pathlib import Path

from .fix_rng import _align, _layout, _va_offset
from .ini_auto_loading_payload import pe_checksum
from .patch_io import replace_verified, transient_error

NAME = "temporal_legionnaire_ie"
SECTION_NAME = b".tlguard"
MARKER = b"WAW_TEMPORAL_LEGIONNAIRE_IE_V1\0"
IMAGE_BASE = 0x400000
IMAGE_TIMESTAMP = 0x3BDF544E
SITE = 0x4694C1
FIRE = 0x71AF20
CONTINUE = 0x4694C6
ORIGINAL = bytes.fromhex("e8 5a 1a 2b 00")
# Includes the pushed EDI and the load of ECX = [ECX+0x274]. The continuation
# signature catches a mismatched build without overlapping the patched call.
CONTEXT_BEFORE = bytes.fromhex("8b 8e b0 00 00 00 57 8b 89 74 02 00 00")
CONTEXT_AFTER = bytes.fromhex("e9 d9 05 00 00")


def build_payload(base):
    """Build a null guard trampoline at ``base``.

    Non-null executes the original thiscall with the existing pushed EDI
    argument and then resumes at the original continuation. Null drops that
    already-pushed argument before resuming. The payload marker is not executed.
    """
    code = bytearray(b"\x85\xc9\x74\x0a")  # test ecx,ecx; jz null_path
    code.extend(b"\xe8" + struct.pack("<i", FIRE - (base + len(code) + 5)))
    code.extend(b"\xe9" + struct.pack("<i", CONTINUE - (base + len(code) + 5)))
    code.extend(b"\x83\xc4\x04")  # null_path: add esp,4 (discard pushed EDI)
    code.extend(b"\xe9" + struct.pack("<i", CONTINUE - (base + len(code) + 5)))
    return bytes(code) + MARKER


def _jump(site, target):
    return b"\xe9" + struct.pack("<i", target - site - 5)


def _section(data):
    layout = _layout(data)
    if layout[4] != IMAGE_BASE or struct.unpack_from("<I", data, layout[0] + 8)[0] != IMAGE_TIMESTAMP:
        raise ValueError("Unsupported gamemd.exe image for temporal IFV guard")
    return next((item for item in layout[6] if item[0] == SECTION_NAME), None)


def _context_ok(data):
    before = _va_offset(data, SITE - len(CONTEXT_BEFORE))
    after = _va_offset(data, CONTINUE)
    if bytes(data[before:before + len(CONTEXT_BEFORE)]) != CONTEXT_BEFORE:
        raise ValueError("Temporal IFV guard context signature mismatch")
    if bytes(data[after:after + len(CONTEXT_AFTER)]) != CONTEXT_AFTER:
        raise ValueError("Temporal IFV guard continuation signature mismatch")


def _verify(data, enabled=True):
    _context_ok(data)
    section = _section(data)
    if not section:
        return False
    _, virtual_size, virtual_address, raw_size, raw_offset, _ = section
    base = IMAGE_BASE + virtual_address
    expected = build_payload(base)
    if (virtual_size != len(expected) or raw_size < len(expected)
            or bytes(data[raw_offset:raw_offset + len(expected)]) != expected):
        return False
    hook = _va_offset(data, SITE)
    wanted = _jump(SITE, base) if enabled else ORIGINAL
    return bytes(data[hook:hook + len(ORIGINAL)]) == wanted


def is_applied(path, strict=False):
    try:
        return _verify(Path(path).read_bytes())
    except OSError:
        if strict:
            raise
        return False
    except (ValueError, IndexError, struct.error):
        return False


def apply(path):
    try:
        data = bytearray(Path(path).read_bytes())
        if _verify(data):
            return {"success": True, "patches_applied": 0,
                    "message": "Temporal IFV null guard is already installed"}
        section = _section(data)
        hook = _va_offset(data, SITE)
        if section:
            if not _verify(data, False):
                raise ValueError("Temporal IFV guard section is damaged or conflicts with another patch")
            data[hook:hook + len(ORIGINAL)] = _jump(SITE, IMAGE_BASE + section[2])
        else:
            if bytes(data[hook:hook + len(ORIGINAL)]) != ORIGINAL:
                raise ValueError("Temporal IFV guard call signature mismatch")
            pe, count, table, (section_alignment, file_alignment), base, size_offset, sections = _layout(data)
            if len(data) != max(item[4] + item[3] for item in sections if item[3]):
                raise ValueError("Refusing to patch gamemd.exe with an overlay")
            rva = _align(max(item[2] + max(item[1], item[3]) for item in sections), section_alignment)
            raw = _align(len(data), file_alignment)
            image = build_payload(base + rva)
            raw_size = _align(len(image), file_alignment)
            header = table + count * 40
            if header + 40 > min(item[4] for item in sections if item[3]):
                raise ValueError("PE section table has no room for the temporal IFV guard")
            data.extend(bytes(raw - len(data)) + image + bytes(raw_size - len(image)))
            struct.pack_into("<8sIIIIIIHHI", data, header, SECTION_NAME,
                             len(image), rva, raw_size, raw, 0, 0, 0, 0, 0x60000020)
            struct.pack_into("<H", data, pe + 6, count + 1)
            struct.pack_into("<I", data, size_offset,
                             _align(rva + len(image), section_alignment))
            data[hook:hook + len(ORIGINAL)] = _jump(SITE, base + rva)
            checksum_offset = pe + 24 + 64
        if section:
            checksum_offset = _layout(data)[0] + 24 + 64
        struct.pack_into("<I", data, checksum_offset, pe_checksum(data, checksum_offset))
        replace_verified(path, data, is_applied)
        return {"success": True, "patches_applied": 1,
                "message": "Installed Temporal IFV null guard"}
    except Exception as exc:
        return {"success": False, "patches_applied": 0, "message": str(exc),
                "retryable": transient_error(exc)}


def remove(path):
    try:
        data = bytearray(Path(path).read_bytes())
        if not _verify(data):
            raise ValueError("Temporal IFV guard is missing or damaged; refusing removal")
        hook = _va_offset(data, SITE)
        data[hook:hook + len(ORIGINAL)] = ORIGINAL
        pe = _layout(data)[0]
        struct.pack_into("<I", data, pe + 24 + 64, pe_checksum(data, pe + 24 + 64))
        replace_verified(path, data, lambda candidate, strict=False:
                         _verify(Path(candidate).read_bytes(), False))
        return {"success": True, "message": "Temporal IFV null guard removed"}
    except Exception as exc:
        return {"success": False, "message": str(exc),
                "retryable": transient_error(exc)}
