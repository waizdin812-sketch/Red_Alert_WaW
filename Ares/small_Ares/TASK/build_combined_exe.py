"""Build one gamemd.exe with the requested TASK features.

The pipeline is deliberately in-memory: jump is applied first, then each
feature appends/rewrites the same PE image.  Existing standalone patch scripts
are kept as the source of the tested payloads; this file supplies the missing
composition layer.

Example:
    python build_combined_exe.py gamemd_359.exe gamemd_359_ini.exe \
        --features ini_auto_loading
"""
from __future__ import print_function

import argparse
import hashlib
import importlib.util
import os
import struct
import sys


HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
LAUNCHER_CORE = os.path.join(ROOT, "launcher_lib", "core")

EXPECTED_TIMESTAMP = 0x3BDF544E
HOOK_VA = 0x004FB64B
HOOK_RETURN_VA = 0x004FB650
EXPECTED_HOOK = bytes.fromhex("E8 50 EB FC FF")
SECTION_CHARACTERISTICS = 0xE0000020
INI_SECTION_NAME = b".aloini\0"

# Permit another NPSE build only when every native entry point used by the
# injected payload still has the verified 357/359 prologue.  This is stronger
# than checking only the common PE timestamp.
INI_CODE_SIGNATURES = {
    0x004FB64B: bytes.fromhex("E8 50 EB FC FF 8B 54 24 48 8B 44 24"),
    0x004CA1A0: bytes.fromhex("83 EC 0C 33 D2 B8 36 00 00 00 56 8B"),
    0x00528A10: bytes.fromhex("83 EC 0C 33 C0 53 55 57 8B 7C 24 28"),
    0x004733A0: bytes.fromhex("56 8B 74 24 08 57 8B F9 85 F6 74 7E"),
    0x00710470: bytes.fromhex("56 8B 74 24 08 85 F6 74 1E 8B 06 8B"),
}

# These are the NPSE images currently present in this workspace.  Their
# relevant code/data addresses and jump patch bytes are identical, but their
# whole-file hashes differ.  Other images are accepted only after the jump
# bytes and timestamp independently validate.
KNOWN_HASHES = {
    "d33a5271b0b79ef6b3ff8160458e23e9a4346e075811970695497c12700c4e8f": "357_jump",
    "e438cd602f7ad03ea1bec4be9b9ae057766d14d168a6f69e869caed30b5dbf41": "359",
    "1323c3eb714d99a35a6df7a271e668a6f7876855ab88255024197267caea592d": "359_jump",
}


def _load_module(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise ValueError("cannot load feature module: " + path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _u16(data, offset):
    return struct.unpack_from("<H", data, offset)[0]


def _u32(data, offset):
    return struct.unpack_from("<I", data, offset)[0]


def _align(value, alignment):
    return (value + alignment - 1) & ~(alignment - 1)


def _pe_layout(data):
    pe = _u32(data, 0x3C)
    if data[pe:pe + 4] != b"PE\0\0":
        raise ValueError("invalid PE signature")
    file_header = pe + 4
    optional = file_header + 20
    optional_size = _u16(data, file_header + 16)
    if _u16(data, optional) != 0x10B:
        raise ValueError("input is not PE32")
    section_count = _u16(data, file_header + 2)
    section_table = optional + optional_size
    image_base = _u32(data, optional + 28)
    sections = []
    for index in range(section_count):
        header = section_table + index * 40
        sections.append({
            "header": header,
            "name": bytes(data[header:header + 8]),
            "virtual_size": _u32(data, header + 8),
            "virtual_address": _u32(data, header + 12),
            "raw_size": _u32(data, header + 16),
            "raw_offset": _u32(data, header + 20),
            "characteristics": _u32(data, header + 36),
        })
    return {
        "pe": pe,
        "file_header": file_header,
        "optional": optional,
        "optional_size": optional_size,
        "section_count": section_count,
        "section_table": section_table,
        "image_base": image_base,
        "section_alignment": _u32(data, optional + 32),
        "file_alignment": _u32(data, optional + 36),
        "sections": sections,
    }


def _rva_to_offset(layout, rva):
    for section in layout["sections"]:
        begin = section["virtual_address"]
        end = begin + max(section["virtual_size"], section["raw_size"])
        if begin <= rva < end:
            return section["raw_offset"] + rva - begin
    raise ValueError("RVA 0x%08X is not mapped" % rva)


def _pe_checksum(data, checksum_offset):
    checksum = 0
    padded = data + b"\0" * ((4 - len(data) % 4) % 4)
    for offset in range(0, len(padded), 4):
        value = 0 if offset == checksum_offset else _u32(padded, offset)
        checksum = (checksum & 0xFFFFFFFF) + value + (checksum >> 32)
        checksum = (checksum & 0xFFFFFFFF) + (checksum >> 32)
    checksum = (checksum & 0xFFFF) + (checksum >> 16)
    checksum += checksum >> 16
    return (checksum & 0xFFFF) + len(data)


def _load_jump_constants():
    path = os.path.join(LAUNCHER_CORE, "patch", "jumpover_list.py")
    return _load_module(path, "combined_jump_patch")


def _apply_jump(data):
    """Apply the launcher jump patch to a bytearray, with no file I/O."""
    patch = _load_jump_constants()
    layout = _pe_layout(data)
    if _u32(data, layout["file_header"] + 4) != EXPECTED_TIMESTAMP:
        raise ValueError("unsupported PE timestamp; expected NPSE 0x%08X" % EXPECTED_TIMESTAMP)

    applied = 0
    for offset, expected, replacement in patch._SKIP_PATCHES:
        actual = bytes(data[offset:offset + len(expected)])
        if actual == replacement:
            continue
        if actual != expected:
            raise ValueError(
                "jump patch mismatch at 0x%08X: expected %s, got %s" %
                (offset, expected.hex(" "), actual.hex(" ")))
        data[offset:offset + len(replacement)] = replacement
        applied += 1

    marker = bytes(data[patch._JUMP_MARKER_OFFSET:
                        patch._JUMP_MARKER_OFFSET + len(patch._JUMP_MARKER)])
    if marker != patch._JUMP_MARKER:
        raise ValueError("jump patch marker was not produced")
    return applied


def _load_ini_feature():
    path = os.path.join(HERE, "ini_auto_loading", "patch_bfrt_autoload.py")
    return _load_module(path, "combined_ini_autoload")


def _load_randomset_feature():
    path = os.path.join(HERE, "randomset", "patch_randomset.py")
    return _load_module(path, "combined_randomset")


def _validate_ini_compatibility(data, layout):
    for va, expected in INI_CODE_SIGNATURES.items():
        offset = _rva_to_offset(layout, va - layout["image_base"])
        actual = bytes(data[offset:offset + len(expected)])
        if actual != expected:
            raise ValueError(
                "INI autoload is not compatible at VA 0x%08X: expected %s, got %s" %
                (va, expected.hex(" "), actual.hex(" ")))


def _append_ini_autoload(data):
    """Append the tested INI autoload payload to the current PE image."""
    feature = _load_ini_feature()
    layout = _pe_layout(data)
    _validate_ini_compatibility(data, layout)
    if any(section["name"] == INI_SECTION_NAME for section in layout["sections"]):
        raise ValueError("input already contains the .aloini feature section")

    new_header = layout["section_table"] + layout["section_count"] * 40
    first_raw = min(section["raw_offset"] for section in layout["sections"])
    if new_header + 40 > first_raw or any(data[new_header:new_header + 40]):
        raise ValueError("PE headers have no empty slot for .aloini")

    last_virtual_end = max(
        section["virtual_address"] + max(section["virtual_size"], section["raw_size"])
        for section in layout["sections"])
    last_raw_end = max(
        section["raw_offset"] + section["raw_size"]
        for section in layout["sections"])
    if last_raw_end != len(data):
        raise ValueError("input has overlay data; refusing to move it")

    hook_offset = _rva_to_offset(layout, HOOK_VA - layout["image_base"])
    if bytes(data[hook_offset:hook_offset + 5]) != EXPECTED_HOOK:
        raise ValueError("INI feature requires the unhooked production CALL")

    new_rva = _align(last_virtual_end, layout["section_alignment"])
    new_raw = _align(last_raw_end, layout["file_alignment"])
    new_va = layout["image_base"] + new_rva
    stub = feature.build_stub(new_va)
    raw_size = _align(len(stub), layout["file_alignment"])
    if len(stub) > 0x2000:
        raise ValueError("INI autoload payload exceeds two pages")
    for forbidden in (b"small_ares_hook.log\0", b"[SmallAres] AutoLoad",
                      b"make_units.log\0", b"\xFF\x15\xBC\x11\x7E\x00",
                      b"\xFF\x15\xA0\x11\x7E\x00",
                      b"\xFF\x15\xC0\x11\x7E\x00",
                      b"\xFF\x15\xE0\x11\x7E\x00"):
        if forbidden in stub:
            raise ValueError("INI autoload payload unexpectedly contains logging code")
    if new_raw > len(data):
        data.extend(b"\0" * (new_raw - len(data)))
    data.extend(stub)
    data.extend(b"\0" * (raw_size - len(stub)))

    struct.pack_into("<8sIIIIIIHHI", data, new_header,
                     INI_SECTION_NAME, len(stub), new_rva, raw_size, new_raw,
                     0, 0, 0, 0, SECTION_CHARACTERISTICS)
    struct.pack_into("<H", data, layout["file_header"] + 2,
                     layout["section_count"] + 1)
    struct.pack_into("<I", data, layout["optional"] + 56,
                     _align(new_rva + len(stub), layout["section_alignment"]))
    data[hook_offset:hook_offset + 5] = b"\xE9" + struct.pack(
        "<i", new_va - (HOOK_VA + 5))

    checksum_offset = layout["optional"] + 64
    struct.pack_into("<I", data, checksum_offset, 0)
    struct.pack_into("<I", data, checksum_offset,
                     _pe_checksum(bytes(data), checksum_offset))
    return len(stub)


def _append_randomset(data):
    """Append the deterministic RNG bootstrap and hook InitRandom."""
    feature = _load_randomset_feature()
    layout = _pe_layout(data)
    section_name = feature.SECTION_NAME
    if any(section["name"] == section_name for section in layout["sections"]):
        raise ValueError("input already contains the .rsrng feature section")

    hook_offset = _rva_to_offset(
        layout, feature.HOOK_VA - layout["image_base"])
    actual_hook = bytes(data[hook_offset:hook_offset + len(feature.EXPECTED_HOOK)])
    if actual_hook != feature.EXPECTED_HOOK:
        raise ValueError(
            "randomset hook mismatch at 0x%08X: expected %s, got %s" %
            (feature.HOOK_VA, feature.EXPECTED_HOOK.hex(" "), actual_hook.hex(" ")))

    new_header = layout["section_table"] + layout["section_count"] * 40
    first_raw = min(section["raw_offset"] for section in layout["sections"])
    if new_header + 40 > first_raw or any(data[new_header:new_header + 40]):
        raise ValueError("PE headers have no empty slot for .rsrng")

    last_virtual_end = max(
        section["virtual_address"] + max(section["virtual_size"], section["raw_size"])
        for section in layout["sections"])
    last_raw_end = max(
        section["raw_offset"] + section["raw_size"]
        for section in layout["sections"])
    if last_raw_end != len(data):
        raise ValueError("input has overlay data; refusing to move it")

    new_rva = _align(last_virtual_end, layout["section_alignment"])
    new_raw = _align(last_raw_end, layout["file_alignment"])
    new_va = layout["image_base"] + new_rva
    stub = feature.build_stub(new_va)
    raw_size = _align(len(stub), layout["file_alignment"])
    if len(stub) > 0x2000:
        raise ValueError("randomset payload exceeds two pages")
    if new_raw > len(data):
        data.extend(b"\0" * (new_raw - len(data)))
    data.extend(stub)
    data.extend(b"\0" * (raw_size - len(stub)))

    struct.pack_into("<8sIIIIIIHHI", data, new_header,
                     section_name, len(stub), new_rva, raw_size, new_raw,
                     0, 0, 0, 0, feature.SECTION_CHARACTERISTICS)
    struct.pack_into("<H", data, layout["file_header"] + 2,
                     layout["section_count"] + 1)
    struct.pack_into("<I", data, layout["optional"] + 56,
                     _align(new_rva + len(stub), layout["section_alignment"]))
    data[hook_offset:hook_offset + 5] = b"\xE9" + struct.pack(
        "<i", new_va - (feature.HOOK_VA + 5))

    checksum_offset = layout["optional"] + 64
    struct.pack_into("<I", data, checksum_offset, 0)
    struct.pack_into("<I", data, checksum_offset,
                     _pe_checksum(bytes(data), checksum_offset))
    return len(stub)


FEATURES = {
    "ini_auto_loading": _append_ini_autoload,
    "randomset": _append_randomset,
}

DEFAULT_FEATURES = ["ini_auto_loading", "randomset"]


def build_combined_exe(source_path, output_path, features):
    """Build *output_path* from *source_path* using the requested feature list.

    The list is ordered.  Jump is always applied first; feature names then run
    in list order.  Unknown names and duplicate/overlapping features fail
    before the output is written.
    """
    requested = list(features or [])
    if len(set(requested)) != len(requested):
        raise ValueError("feature list contains duplicates: %r" % requested)
    unknown = [name for name in requested if name not in FEATURES]
    if unknown:
        raise ValueError("unsupported TASK feature(s): %s; supported: %s" %
                         (", ".join(unknown), ", ".join(sorted(FEATURES))))
    if not os.path.isfile(source_path):
        raise FileNotFoundError(source_path)
    with open(source_path, "rb") as source_file:
        data = bytearray(source_file.read())
    source_hash = hashlib.sha256(data).hexdigest()
    source_kind = KNOWN_HASHES.get(source_hash, "unknown")

    jump_count = _apply_jump(data)
    feature_results = []
    for name in requested:
        feature_results.append((name, FEATURES[name](data)))

    # Recompute and validate the final PE before touching the destination.
    final_layout = _pe_layout(data)
    hook_offset = _rva_to_offset(final_layout, HOOK_VA - final_layout["image_base"])
    if requested and data[hook_offset:hook_offset + 1] != b"\xE9":
        raise ValueError("final feature pipeline did not install a Hook jump")
    checksum_offset = final_layout["optional"] + 64
    stored = _u32(data, checksum_offset)
    check_data = bytearray(data)
    struct.pack_into("<I", check_data, checksum_offset, 0)
    if stored != _pe_checksum(bytes(check_data), checksum_offset):
        raise ValueError("final PE checksum validation failed")

    output_path = os.path.abspath(output_path)
    if os.path.abspath(source_path) == output_path:
        raise ValueError("output must differ from source; refusing in-place overwrite")
    temporary = output_path + ".tmp"
    try:
        with open(temporary, "wb") as output_file:
            output_file.write(data)
        os.replace(temporary, output_path)
    except Exception:
        try:
            if os.path.exists(temporary):
                os.remove(temporary)
        except OSError:
            pass
        raise

    return {
        "source": os.path.abspath(source_path),
        "source_sha256": source_hash,
        "source_kind": source_kind,
        "output": output_path,
        "features": requested,
        "jump_patches_applied": jump_count,
        "feature_results": feature_results,
        "output_sha256": hashlib.sha256(data).hexdigest(),
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source_pos", nargs="?", help="input gamemd EXE")
    parser.add_argument("output_pos", nargs="?", help="combined output EXE")
    parser.add_argument("--source", help="input gamemd EXE")
    parser.add_argument("--output", help="combined output EXE")
    parser.add_argument("--features", nargs="+", default=DEFAULT_FEATURES,
                        choices=sorted(FEATURES),
                        help="TASK subfolder feature names")
    args = parser.parse_args(argv)
    source = args.source or args.source_pos or "gamemd_359.exe"
    output = args.output or args.output_pos or "gamemd_359_combined.exe"
    result = build_combined_exe(source, output, args.features)
    print("source:", result["source"])
    print("source sha256:", result["source_sha256"], "(%s)" % result["source_kind"])
    print("jump patches applied:", result["jump_patches_applied"])
    print("features:", ", ".join(result["features"]))
    for name, size in result["feature_results"]:
        print("feature %s: payload size %d" % (name, size))
    print("output sha256:", result["output_sha256"])
    print("created:", result["output"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
