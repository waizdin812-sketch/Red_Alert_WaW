"""Exclude passive houses from native and NPSE primary-enemy anger ranking."""
import struct
from pathlib import Path
from .fix_rng import _layout, _align, _va_offset
from .ini_auto_loading_payload import X86, pe_checksum
from .patch_io import replace_verified, transient_error

NAME = 'ai_ignore_neutral'
SECTION_NAME = b'.aineutr'
HOOKS = {
    0x5047E2: ('native', bytes.fromhex('8b77048b173bf3')),
    0xBA0B95: ('npse', bytes.fromhex('8b77048b173bf3')),
    0x6F7CA0: ('autotarget', bytes.fromhex('83ec2c5355')),
    0xBA0C13: ('fallback', bytes.fromhex('8b8834610100')),
}
_RANK_CONTEXT = bytes.fromhex('7e3b8a8af501000084c9753185d274273bd074298b4a308b68303bcd741f83f9ff7414bd01000000d3e585a8885700000f95c184c975068bde89542414')
CONTEXT_SIGNATURES = {
    0x5047E9: _RANK_CONTEXT,
    0xBA0B9C: _RANK_CONTEXT,
    0x6F7CA5: bytes.fromhex('56578bf98b07ff90300300008b74244c'),
    0xBA0C19: bytes.fromhex('8988005600005bc20800'),
}


def build_payload(base):
    x = X86(base)
    entries = {}
    for site, (name, original) in HOOKS.items():
        if name not in ('native', 'npse'):
            continue
        entries[name] = base + len(x.code)
        # EAX = ranking house, EDI = AngerStruct, EBX = best anger.
        x.emit(bytes.fromhex('8b77048b179c51'))
        x.emit(bytes.fromhex('80b8ec01000000'))  # human owners retain native behavior
        x.branch(bytes.fromhex('0f85'), name + '_native')
        x.emit(bytes.fromhex('85d2'))
        x.branch(bytes.fromhex('0f84'), name + '_skip')
        x.emit(bytes.fromhex('8b4a3485c9'))
        x.branch(bytes.fromhex('0f84'), name + '_skip')
        x.emit(bytes.fromhex('80b9a601000000'))
        x.branch(bytes.fromhex('0f85'), name + '_skip')
        x.label(name + '_native')
        x.emit(bytes.fromhex('599d3bf3'))
        x.jump(site + len(original))
        x.label(name + '_skip')
        x.emit(bytes.fromhex('599d'))
        x.jump(0x504826 if name == 'native' else 0xBA0BD9)
    entries['fallback'] = base + len(x.code)
    x.emit(HOOKS[0xBA0C13][1] + bytes.fromhex('9c60'))
    x.emit(bytes.fromhex('80b8ec01000000'))
    x.branch(bytes.fromhex('0f85'), 'fallback_done')
    x.emit(bytes.fromhex('85c9'))
    x.branch(bytes.fromhex('0f88'), 'fallback_invalid')
    x.emit(bytes.fromhex('3b0d3802a800'))
    x.branch(bytes.fromhex('0f8d'), 'fallback_invalid')
    x.emit(bytes.fromhex('8b152c02a8008b148a85d2'))
    x.branch(bytes.fromhex('0f84'), 'fallback_invalid')
    x.emit(bytes.fromhex('8b523485d2'))
    x.branch(bytes.fromhex('0f84'), 'fallback_invalid')
    x.emit(bytes.fromhex('80baa601000000'))
    x.branch(bytes.fromhex('0f84'), 'fallback_done')
    x.label('fallback_invalid')
    x.emit(bytes.fromhex('c7442418ffffffff'))
    x.label('fallback_done')
    x.emit(bytes.fromhex('619d'))
    x.jump(0xBA0C19)
    entries['autotarget'] = base + len(x.code)
    x.emit(bytes.fromhex('9c608b811c02000085c0'))
    x.branch(bytes.fromhex('0f84'), 'auto_native')
    x.emit(bytes.fromhex('80b8ec01000000'))
    x.branch(bytes.fromhex('0f85'), 'auto_native')
    # Original argument 4 is a Techno target, stack +16 before pushfd/pushad.
    x.emit(bytes.fromhex('8b44243485c0'))
    x.branch(bytes.fromhex('0f84'), 'auto_reject')
    x.emit(bytes.fromhex('8b801c02000085c0'))
    x.branch(bytes.fromhex('0f84'), 'auto_reject')
    x.emit(bytes.fromhex('8b403485c0'))
    x.branch(bytes.fromhex('0f84'), 'auto_reject')
    x.emit(bytes.fromhex('80b8a601000000'))
    x.branch(bytes.fromhex('0f85'), 'auto_reject')
    x.label('auto_native')
    x.emit(bytes.fromhex('619d') + HOOKS[0x6F7CA0][1])
    x.jump(0x6F7CA5)
    x.label('auto_reject')
    x.emit(bytes.fromhex('c744241c00000000619dc21c00'))
    x.emit(b'WAW_AI_IGNORE_NEUTRAL_V1' + bytes([0]))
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
            raise ValueError('AI 中立仇恨调用上下文不匹配: %08X' % site)


def is_applied(path, strict=False):
    try: return _verify(Path(path).read_bytes())
    except OSError:
        if strict: raise
        return False
    except (ValueError, IndexError, struct.error): return False


def apply(path):
    try:
        data = bytearray(Path(path).read_bytes())
        if _verify(data): return dict(success=True, patches_applied=0, message='AI 中立仇恨过滤已安装')
        section = _section(data)
        if section and not _verify(data, False): raise ValueError('AI 中立仇恨补丁已损坏或入口冲突')
        for site, (_, original) in HOOKS.items():
            off = _va_offset(data, site)
            if bytes(data[off:off+len(original)]) != original: raise ValueError('AI 中立仇恨入口签名不匹配: %08X' % site)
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
        return dict(success=True, patches_applied=len(HOOKS), message='已安装AI 中立仇恨过滤')
    except Exception as exc:
        return dict(success=False, patches_applied=0, message=str(exc), retryable=transient_error(exc))


def remove(path):
    try:
        data = bytearray(Path(path).read_bytes())
        if not _verify(data): raise ValueError('AI 中立仇恨补丁缺失或损坏，拒绝撤销')
        for site, (_, original) in HOOKS.items():
            off = _va_offset(data,site)
            data[off:off+len(original)] = original
        pe = _layout(data)[0]
        struct.pack_into('<I',data,pe+24+64,pe_checksum(data,pe+24+64))
        replace_verified(path,data,lambda p, strict=False: _verify(Path(p).read_bytes(),False))
        return dict(success=True,message='AI 中立仇恨过滤已关闭')
    except Exception as exc:
        return dict(success=False,message=str(exc),retryable=transient_error(exc))
