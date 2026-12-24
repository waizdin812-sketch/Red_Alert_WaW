"""Guard AI candidate speed-table lookups against stale state."""
import struct
from pathlib import Path

from .fix_rng import _layout, _align, _va_offset
from .ini_auto_loading_payload import X86, pe_checksum
from .patch_io import replace_verified, transient_error

NAME = 'stale_ai_candidate_guard'
LEGACY_NAME = 'ai_sell_ie_guard'
SECTION_NAME = b'.aisell'
LEGACY_MARKER = b'WAW_AI_SELL_IE_GUARD_V1\0'
CURRENT_MARKER = b'WAW_AI_SELL_IE_GUARD_V2_NEGATIVE_INDEX\0'

# These NPSE #359 helpers read inline speed values for slots 0..10 and an
# extension array for larger slots. AI sell and naval candidate crashes reach
# these lookups with invalid object bases or signed-corrupt indices.
HOOKS = {
    0xC29BD8: ('eax_ecx', bytes.fromhex('83f90a7f09')),
    0xC29BF8: ('edx_eax', bytes.fromhex('83f80a7f09')),
    0xC29C18: ('ecx_eax', bytes.fromhex('83f80a7f09')),
    0xC29C38: ('edi_eax', bytes.fromhex('83f80a7f09')),
}
CONTEXT_SIGNATURES = {
    0xC29BDD: bytes.fromhex('dd84c8a0000000eb0c83e90b8b90fc010000dd04ca'),
    0xC29C06: bytes.fromhex('83e80b8b92fc010000dd04c2e9219bacff'),
    0xC29C1D: bytes.fromhex('dd84c1a0000000eb0c83e80b8b89fc010000'),
    0xC29C3D: bytes.fromhex('dd84c7a0000000eb0c83e80b8b8ffc010000'),
}
_CONTINUATIONS = {
    0xC29BD8: 0x6F3705,
    0xC29BF8: 0x6F3738,
    0xC29C18: 0x6F7D44,
    0xC29C38: 0x6FCB71,
}


def _cmp_reg_imm(reg):
    return {'eax': bytes.fromhex('3d00000100'),
            'ecx': bytes.fromhex('81f900000100'),
            'edx': bytes.fromhex('81fa00000100'),
            'edi': bytes.fromhex('81ff00000100')}[reg]


def _base_load(reg):
    return {'eax': bytes.fromhex('8b90fc010000'),
            'ecx': bytes.fromhex('8b91fc010000'),
            'edx': bytes.fromhex('8b92fc010000'),
            'edi': bytes.fromhex('8b97fc010000')}[reg]


def _inline_fld(base, index):
    return {('eax', 'ecx'): bytes.fromhex('dd84c8a0000000'),
            ('edx', 'eax'): bytes.fromhex('dd84c2a0000000'),
            ('ecx', 'eax'): bytes.fromhex('dd84c1a0000000'),
            ('edi', 'eax'): bytes.fromhex('dd84c7a0000000')}[(base, index)]


def _array_fld(index):
    return {'eax': bytes.fromhex('dd04c2'),
            'ecx': bytes.fromhex('dd04ca')}[index]


def _emit_lookup(x, base, index, continuation):
    prefix = base + '_' + index
    ext = prefix + '_extended'
    invalid = prefix + '_invalid'
    # NPSE compares the index with 10 using signed JG. Corrupt negative values
    # therefore enter the inline-table path and address before +0xA0.
    x.emit({'eax': bytes.fromhex('85c0'), 'ecx': bytes.fromhex('85c9')}[index])
    x.branch(bytes.fromhex('0f88'), invalid)
    x.emit(bytes.fromhex('83f80a') if index == 'eax' else bytes.fromhex('83f90a'))
    x.branch(bytes.fromhex('0f8f'), ext)

    # Inline slots still need a real object base before dereferencing it.
    x.emit(_cmp_reg_imm(base))
    x.branch(bytes.fromhex('0f82'), invalid)
    x.emit(_inline_fld(base, index))
    x.jump(continuation)

    x.label(ext)
    x.emit(bytes.fromhex('83e80b') if index == 'eax' else bytes.fromhex('83e90b'))
    # The former index has become a dynamic-array subscript. Keep the native
    # range semantics; only reject values that would wrap the address math.
    x.emit(_cmp_reg_imm(index))
    x.branch(bytes.fromhex('0f87'), invalid)
    x.emit(_cmp_reg_imm(base))
    x.branch(bytes.fromhex('0f82'), invalid)
    x.emit(_base_load(base) + bytes.fromhex('85d2'))
    x.branch(bytes.fromhex('0f84'), invalid)
    # A stale teardown pointer can be nonzero but still be an impossible
    # process address (the historical reports used 0x02/0x09/0xB9).
    x.emit(bytes.fromhex('81fa00000100'))
    x.branch(bytes.fromhex('0f82'), invalid)
    x.emit(_array_fld(index))
    x.jump(continuation)

    x.label(invalid)
    # These helpers return a floating-point modifier to their caller. An
    # invalid source contributes no modifier and follows the native tail.
    x.emit(bytes.fromhex('d9ee'))  # fldz
    x.jump(continuation)


def build_payload(base):
    x = X86(base)
    entries = {}
    for site, (name, _) in HOOKS.items():
        entries[name] = base + len(x.code)
        if name == 'eax_ecx':
            _emit_lookup(x, 'eax', 'ecx', 0x6F3705)
        elif name == 'edx_eax':
            _emit_lookup(x, 'edx', 'eax', 0x6F3738)
        elif name == 'ecx_eax':
            _emit_lookup(x, 'ecx', 'eax', 0x6F7D44)
        else:
            _emit_lookup(x, 'edi', 'eax', 0x6FCB71)
        x.emit(b'WAW_STALE_AI_CANDIDATE_GUARD_V3\0')
    return x.finish()[0], entries


def _jump(site, target, original):
    return b'\xe9' + struct.pack('<i', target-site-5) + b'\x90'*(len(original)-5)


def _section(data):
    layout = _layout(data)
    if layout[4] != 0x400000 or struct.unpack_from('<I', data, layout[0]+8)[0] != 0x3BDF544E:
        raise ValueError('不支持的游戏镜像')
    return next((s for s in layout[6] if s[0] == SECTION_NAME), None)


def _check_context(data):
    for site, expected in CONTEXT_SIGNATURES.items():
        off = _va_offset(data, site)
        if bytes(data[off:off+len(expected)]) != expected:
            raise ValueError('AI sell IE lookup context mismatch at %08X' % site)


def _verify(data, enabled=True):
    _check_context(data)
    section = _section(data)
    if not section:
        return False
    _, vs, va, rs, raw, _ = section
    blob, entries = build_payload(0x400000 + va)
    if vs != len(blob) or rs < len(blob) or bytes(data[raw:raw+len(blob)]) != blob:
        return False
    for site, (name, original) in HOOKS.items():
        off = _va_offset(data, site)
        expected = _jump(site, entries[name], original) if enabled else original
        if bytes(data[off:off+len(original)]) != expected:
            return False
    return True


def _is_legacy_applied(data):
    """Recognize prior payload versions for an in-place safe upgrade."""
    _check_context(data)
    section = _section(data)
    if not section:
        return False
    _, _, rva, raw_size, raw, _ = section
    section_start = 0x400000 + rva
    section_end = section_start + raw_size
    contents = bytes(data[raw:raw + raw_size])
    if LEGACY_MARKER not in contents and CURRENT_MARKER not in contents:
        return False
    for site, (_, original) in HOOKS.items():
        offset = _va_offset(data, site)
        actual = bytes(data[offset:offset + len(original)])
        if actual[:1] != b'\xe9':
            return False
        target = site + 5 + struct.unpack_from('<i', actual, 1)[0]
        if not section_start <= target < section_end:
            return False
    return True


def is_applied(path, strict=False):
    try:
        data = Path(path).read_bytes()
        return _verify(data) or _is_legacy_applied(data)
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
            return dict(success=True, patches_applied=0, message='失效 AI 候选保护已安装')
        section = _section(data)
        upgrade_legacy = bool(section and _is_legacy_applied(data))
        if section and not upgrade_legacy and not _verify(data, False):
            raise ValueError('AI sell IE patch is damaged or conflicts with another patch')
        if not upgrade_legacy:
            for site, (_, original) in HOOKS.items():
                off = _va_offset(data, site)
                if bytes(data[off:off+len(original)]) != original:
                    raise ValueError('AI candidate guard hook signature mismatch at %08X' % site)
        pe, count, table, (sa, fa), image_base, sizeoff, sections = _layout(data)
        if section:
            rva = section[2]
            raw = section[4]
            blob, _ = build_payload(image_base+rva)
            if len(blob) > section[3]:
                raise ValueError('已有 AI 候选保护节空间不足，无法安全升级')
            data[raw:raw+len(blob)] = blob
            struct.pack_into('<I', data, section[5]+8, len(blob))
        else:
            if len(data) != max(s[4]+s[3] for s in sections if s[3]):
                raise ValueError('refusing PE overlay')
            rva = _align(max(s[2]+max(s[1], s[3]) for s in sections), sa)
            raw = _align(len(data), fa)
            blob, _ = build_payload(image_base+rva)
            rs = _align(len(blob), fa)
            header = table + count*40
            if header+40 > min(s[4] for s in sections if s[3]):
                raise ValueError('PE section table has no free header slot')
            data.extend(bytes(raw-len(data)) + blob + bytes(rs-len(blob)))
            struct.pack_into('<8sIIIIIIHHI', data, header, SECTION_NAME, len(blob), rva, rs, raw,
                             0, 0, 0, 0, 0x60000020)
            struct.pack_into('<H', data, pe+6, count+1)
            struct.pack_into('<I', data, sizeoff, _align(rva+len(blob), sa))
        _, entries = build_payload(image_base+rva)
        for site, (name, original) in HOOKS.items():
            off = _va_offset(data, site)
            data[off:off+len(original)] = _jump(site, entries[name], original)
        struct.pack_into('<I', data, pe+24+64, pe_checksum(data, pe+24+64))
        replace_verified(path, data, is_applied)
        return dict(success=True, patches_applied=len(HOOKS), message='已安装失效 AI 候选保护')
    except Exception as exc:
        return dict(success=False, patches_applied=0, message=str(exc), retryable=transient_error(exc))


def remove(path):
    try:
        data = bytearray(Path(path).read_bytes())
        if not _verify(data) and not _is_legacy_applied(data):
            raise ValueError('AI candidate guard patch is missing or damaged')
        for site, (_, original) in HOOKS.items():
            off = _va_offset(data, site)
            data[off:off+len(original)] = original
        pe = _layout(data)[0]
        struct.pack_into('<I', data, pe+24+64, pe_checksum(data, pe+24+64))
        def removed(path, strict=False):
            try:
                candidate = Path(path).read_bytes()
                if _verify(candidate, False):
                    return True
                return all(
                    bytes(candidate[_va_offset(candidate, site):_va_offset(candidate, site) + len(original)])
                    == original
                    for site, (_, original) in HOOKS.items()
                )
            except (OSError, ValueError, IndexError, struct.error):
                if strict:
                    raise
                return False

        replace_verified(path, data, removed)
        return dict(success=True, message='失效 AI 候选保护已停用')
    except Exception as exc:
        return dict(success=False, message=str(exc), retryable=transient_error(exc))
