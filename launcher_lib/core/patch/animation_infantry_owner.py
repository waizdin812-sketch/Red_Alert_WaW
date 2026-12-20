"""Propagate firing-house ownership to weapon impact MakeInfantry animations."""
import struct
from pathlib import Path
from .fix_rng import _layout, _align, _va_offset
from .animation_unit_rules import unit_flag_reader, type_flag_reader
from .ini_auto_loading_payload import X86, pe_checksum
from .patch_io import replace_verified, transient_error

NAME = 'animation_infantry_owner'
SECTION_NAME = b'.mkowner'
HOOKS = {0x469C93: ('impact', bytes.fromhex('e80882fbff'))}
CONTEXT_SIGNATURES = {
    0x469C90: bytes.fromhex('538bcf'),
    0x469C98: bytes.fromhex('85c0756a'),
    0x421FBC: bytes.fromhex('899e80010000'),
    0x424988: bytes.fromhex('8b868001000085c0740a8a88f501000084c97442'),
    0x4249DE: bytes.fromhex('8b868001000085c00f841e010000'),
    0x4249EC: bytes.fromhex('8b8ec8000000508b914c030000'),
}


def build_payload(base, legacy=False):
    x = X86(base)
    entries = {'impact': base}
    x.call(0x421EA0)  # Original thiscall constructor, consumes seven arguments.
    x.emit(bytes.fromhex('9c60'))  # Preserve its result, all registers and flags.
    x.emit(bytes.fromhex('85c0'))
    x.branch(b'\x0f\x84', 'done')
    x.emit(bytes.fromhex('83b88001000000'))  # Never overwrite an explicit owner.
    x.branch(b'\x0f\x85', 'done')
    x.emit(bytes.fromhex('8b88c800000085c9'))
    x.branch(b'\x0f\x84', 'done')
    x.emit(bytes.fromhex('83b94c03000000'))  # AnimType.MakeInfantry >= 0 only.
    x.branch(b'\x0f\x8c', 'done')
    x.emit(bytes.fromhex('8b8eb000000085c9'))  # Bullet.Owner (firing Techno).
    x.branch(b'\x0f\x84', 'done')
    if legacy != 1:
        if not legacy:
            x.emit(bytes.fromhex('57 8bf8 51 8b8fc8000000'))
        else:
            x.emit(bytes.fromhex('57 8bf8 51'))
        x.branch(b'\xe8', 'read_flag')
        x.emit(bytes.fromhex('85c0 59 8bc7 5f'))
        x.branch(b'\x0f\x84', 'done')
    x.emit(bytes.fromhex('8b891c02000085c9'))  # Techno.Owner.
    x.branch(b'\x0f\x84', 'done')
    x.emit(bytes.fromhex('898880010000'))  # Existing, serialized Anim.Owner.
    x.label('done')
    x.emit(bytes.fromhex('619d'))
    x.jump(0x469C98)
    if legacy != 1:
        x.label('read_flag')
        x.emit(unit_flag_reader(b'AnimationInfantryOwner') if legacy else
               type_flag_reader(b'InfantryFromWarhead', art=True))
    x.emit(b'WAW_ANIMATION_INFANTRY_OWNER_V' + (b'1' if legacy == 1 else b'2' if legacy else b'3') + b'\0')
    return x.finish()[0], entries


def _jump(site, target, original):
    return b'\xe9' + struct.pack('<i', target-site-5) + b'\x90'*(len(original)-5)


def _section(data):
    layout = _layout(data)
    if layout[4] != 0x400000 or struct.unpack_from('<I', data, layout[0]+8)[0] != 0x3BDF544E:
        raise ValueError('不支持的游戏镜像')
    return next((s for s in layout[6] if s[0] == SECTION_NAME), None)


def _verify(data, enabled=True, legacy=False):
    _check_context(data)
    section = _section(data)
    if not section: return False
    _, vs, va, rs, raw, _ = section
    blob, entries = build_payload(0x400000+va, legacy)
    if vs != len(blob) or rs < len(blob) or raw+rs > len(data) or bytes(data[raw:raw+len(blob)]) != blob:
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
            raise ValueError('动画生成步兵所属调用上下文不匹配: %08X' % site)


def is_applied(path, strict=False, include_legacy=False):
    try:
        data = Path(path).read_bytes()
        return _verify(data) or (include_legacy and any(_verify(data, legacy=v) for v in (1, 2)))
    except OSError:
        if strict: raise
        return False
    except (ValueError, IndexError, struct.error): return False


def apply(path):
    try:
        data = bytearray(Path(path).read_bytes())
        if _verify(data): return dict(success=True, patches_applied=0, message='动画生成步兵所属修复已安装')
        section = _section(data)
        if section:
            if not any(_verify(data, enabled, legacy) for enabled, legacy in ((False,False),(True,1),(False,1),(True,2),(False,2))):
                raise ValueError('动画生成步兵所属补丁已损坏或入口冲突')
        else:
            for site, (_, original) in HOOKS.items():
                off = _va_offset(data, site)
                if bytes(data[off:off+len(original)]) != original: raise ValueError('动画生成步兵所属入口签名不匹配: %08X' % site)
        pe, count, table, (sa, fa), base, sizeoff, sections = _layout(data)
        if section:
            _, _, rva, rs, raw, header = section
            blob, _ = build_payload(base+rva)
            if len(blob) > rs: raise ValueError('动画生成步兵所属补丁节空间不足')
            data[raw:raw+len(blob)] = blob
            struct.pack_into('<I',data,header+8,len(blob))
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
        return dict(success=True, patches_applied=len(HOOKS), message='已安装动画生成步兵所属修复')
    except Exception as exc:
        return dict(success=False, patches_applied=0, message=str(exc), retryable=transient_error(exc))


def remove(path):
    try:
        data = bytearray(Path(path).read_bytes())
        legacy = next((v for v in (0, 1, 2) if _verify(data, legacy=v)), None)
        if legacy is None: raise ValueError('动画生成步兵所属补丁缺失或损坏，拒绝撤销')
        for site, (_, original) in HOOKS.items():
            off = _va_offset(data,site)
            data[off:off+len(original)] = original
        pe = _layout(data)[0]
        struct.pack_into('<I',data,pe+24+64,pe_checksum(data,pe+24+64))
        replace_verified(path,data,lambda p, strict=False: _verify(Path(p).read_bytes(),False,legacy))
        return dict(success=True,message='动画生成步兵所属修复已关闭')
    except Exception as exc:
        return dict(success=False,message=str(exc),retryable=transient_error(exc))
