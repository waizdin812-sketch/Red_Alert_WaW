"""Keep native offensive superweapon scores independent of cloak state."""
import struct
from pathlib import Path
from .fix_rng import _layout, _align, _va_offset
from .ini_auto_loading_payload import X86, pe_checksum
from .patch_io import replace_verified, transient_error

NAME = 'ai_superweapon_targeting'
SECTION_NAME = b'.aisw'
HOOKS = {0x50CFAA: ('score', bytes.fromhex('8b6c24188b1530b2a800'))}
CONTEXT_SIGNATURES = {
    0x50CF8C: bytes.fromhex('83bb200200000274158b038bcbff502c83f806752880bbed0600000f751f'),
    0x50CFB4: bytes.fromhex('8d4d0a516a008d8a18020000e81bf814008bf0eb048b6c24188a44241384c00f84b10000003bf5'),
}


def build_payload(base):
    x = X86(base)
    entries = {'score': base}
    # ESI already contains the normal target score. Skip only its random
    # replacement; retain native eligibility and best-candidate comparison.
    x.jump(0x50CFC9)
    x.emit(b'WAW_AI_SUPERWEAPON_TARGETING_V1' + bytes([0]))
    return x.finish()[0], entries


def _jump(site, target, original):
    return b'\xe9' + struct.pack('<i', target-site-5) + b'\x90'*(len(original)-5)


def _section(data):
    layout = _layout(data)
    if layout[4] != 0x400000 or struct.unpack_from('<I', data, layout[0]+8)[0] != 0x3BDF544E:
        raise ValueError('不支持的游戏镜像')
    return next((s for s in layout[6] if s[0] == SECTION_NAME), None)


def _verify(data, enabled=True):
    _check_context(data)
    section = _section(data)
    if not section: return False
    _, vs, va, rs, raw, _ = section
    blob, entries = build_payload(0x400000+va)
    if vs != len(blob) or rs < len(blob) or bytes(data[raw:raw+len(blob)]) != blob:
        return False
    for site, (name, original) in HOOKS.items():
        off = _va_offset(data, site)
        expected = _jump(site, entries[name], original) if enabled else original
        if bytes(data[off:off+len(original)]) != expected: return False
    return True


def _check_context(data):
    for site, expected in CONTEXT_SIGNATURES.items():
        off = _va_offset(data, site)
        if bytes(data[off:off+len(expected)]) != expected:
            raise ValueError('AI 超武目标评分调用上下文不匹配: %08X' % site)


def is_applied(path, strict=False):
    try: return _verify(Path(path).read_bytes())
    except OSError:
        if strict: raise
        return False
    except (ValueError, IndexError, struct.error): return False


def apply(path):
    try:
        data = bytearray(Path(path).read_bytes())
        if _verify(data): return dict(success=True, patches_applied=0, message='AI 超武目标评分过滤已安装')
        section = _section(data)
        if section and not _verify(data, False): raise ValueError('AI 超武目标评分补丁已损坏或入口冲突')
        for site, (_, original) in HOOKS.items():
            off = _va_offset(data, site)
            if bytes(data[off:off+len(original)]) != original: raise ValueError('AI 超武目标评分入口签名不匹配: %08X' % site)
        pe, count, table, (sa, fa), base, sizeoff, sections = _layout(data)
        if section:
            rva = section[2]
        else:
            if len(data) != max(s[4]+s[3] for s in sections if s[3]): raise ValueError('拒绝带 overlay 的镜像')
            rva = _align(max(s[2]+max(s[1],s[3]) for s in sections),sa)
            raw = _align(len(data),fa)
            blob, _ = build_payload(base+rva)
            rs = _align(len(blob),fa)
            header = table+count*40
            if header+40 > min(s[4] for s in sections if s[3]): raise ValueError('PE 节表空间不足')
            data.extend(bytes(raw-len(data))+blob+bytes(rs-len(blob)))
            struct.pack_into('<8sIIIIIIHHI',data,header,SECTION_NAME,len(blob),rva,rs,raw,0,0,0,0,0x60000020)
            struct.pack_into('<H',data,pe+6,count+1)
            struct.pack_into('<I',data,sizeoff,_align(rva+len(blob),sa))
        _, entries = build_payload(base+rva)
        for site, (name, original) in HOOKS.items():
            off = _va_offset(data, site)
            data[off:off+len(original)] = _jump(site,entries[name],original)
        struct.pack_into('<I',data,pe+24+64,pe_checksum(data,pe+24+64))
        replace_verified(path,data,is_applied)
        return dict(success=True, patches_applied=len(HOOKS), message='已安装AI 超武目标评分过滤')
    except Exception as exc:
        return dict(success=False, patches_applied=0, message=str(exc), retryable=transient_error(exc))


def remove(path):
    try:
        data = bytearray(Path(path).read_bytes())
        if not _verify(data): raise ValueError('AI 超武目标评分补丁缺失或损坏，拒绝撤销')
        for site, (_, original) in HOOKS.items():
            off = _va_offset(data,site)
            data[off:off+len(original)] = original
        pe = _layout(data)[0]
        struct.pack_into('<I',data,pe+24+64,pe_checksum(data,pe+24+64))
        replace_verified(path,data,lambda p, strict=False: _verify(Path(p).read_bytes(),False))
        return dict(success=True,message='AI 超武目标评分过滤已关闭')
    except Exception as exc:
        return dict(success=False,message=str(exc),retryable=transient_error(exc))
