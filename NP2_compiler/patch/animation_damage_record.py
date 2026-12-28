"""Attribute delayed animation/radiation damage to its original firing unit.

The native damage/death/experience routines remain authoritative. Persistent
IDs are resolved against the live Techno array; no saved raw unit pointers.
"""
import hashlib
import struct
from pathlib import Path

from . import animation_damage_record_payload as payload
from . import animation_damage_record_v2 as v2
from . import animation_damage_record_v3 as v3
from . import animation_damage_record_legacy_payload as legacy_payload
from .fix_rng import _layout, _align, _va_offset
from .ini_auto_loading_payload import pe_checksum
from .patch_io import replace_verified, transient_error

NAME = 'animation_damage_record'
SECTION_NAME = b'.dmgattr'
MARKER = b'WAW_DAMAGE_ATTRIBUTION_V4\0'


# Validate the relevant native interiors too, not only overwritten instructions.
# Patched hook bytes are normalized before comparison for idempotent verification.
ROUTINE_HASHES = (
    (0x5F6250, 0x5F6351, '728e1bca884a3665f740aafed209d03b43e08de04c46c8c27bfc681b13543331'),
    (0x4664C0, 0x46655E, '25de260843e71315b0b7d6d59ecb9e83bc2acab2da103bd44a6d40fa45223442'),
    (0x469130, 0x46920B, 'd54a26928566ab18a0b3e1fa47bd1ed1473ddc230a6f5dd8cf262faec23f40b9'),
    (0x424604, 0x42464C, '8ca5b8212ca42d8e9d127393979ee147c7b4ce080db460b38c6a932234d2ff1a'),
    (0x4DA60F, 0x4DA63B, '93e3828dea1ec85044cbeca846afaf847795551537b011920764a8318ee6e4fd'),
    (0xB94CD0, 0xB94D05, 'a611039ca9dbd3c6ac3070571291b819ca2098d9289576fbebc7dfa6854a1cd1'),
    (0xB93248, 0xB9327D, '75443787e6939d0177d2f1809624ed36a28e6eac0df8ca6b83886d4b7c8ae164'),
    (0x65B1E0, 0x65B29A, 'eb4105501f2c3eac42080335d39fbabf09ac08ff781016fa4f41890b1f764259'),
)


def _check_routines(data, patched=False):
    from .damage_guards import quiet_radiation
    quiet = quiet_radiation._verify(data, True)
    for start, end, expected in ROUTINE_HASHES:
        off = _va_offset(data, start)
        body = bytearray(data[off:off + end - start])
        if quiet:
            for site, original in quiet_radiation.sites.values():
                if start <= site and site + len(original) <= end:
                    body[site-start:site-start+len(original)] = original
        if patched:
            for site, original in payload.HOOKS.values():
                original = bytes.fromhex(original)
                if start <= site and site + len(original) <= end:
                    body[site-start:site-start+len(original)] = original
        if hashlib.sha256(body).hexdigest() != expected:
            raise ValueError('Unsupported damage routine: 0x%08X' % start)


def _verify(data, enabled=True, legacy=False):
    layout = _layout(data)
    if layout[4] != 0x400000 or struct.unpack_from('<I', data, layout[0]+8)[0] != 0x3BDF544E:
        return False
    for name, vs, va, rs, raw, header in layout[6]:
        if name != SECTION_NAME:
            continue
        code, entries = {0: payload, 1: legacy_payload, 2: v2, 3: v3}[legacy].build(layout[4] + va)
        marker = b'WAW_DAMAGE_ATTRIBUTION_V%d\0' % int(legacy) if legacy else MARKER
        if vs != 0xF008 or rs < len(code)+len(marker) or raw+rs > len(data):
            return False
        if bytes(data[raw:raw+len(code)]) != code:
            return False
        if bytes(data[raw+len(code):raw+len(code)+len(marker)]) != marker:
            return False
        for kind, (site, original) in payload.HOOKS.items():
            original = bytes.fromhex(original)
            expected = b'\xe9' + struct.pack('<i', entries.get(kind,site)-site-5) + b'\x90'*(len(original)-5)
            if not enabled or kind not in entries:
                expected = original
            off = _va_offset(data, site)
            if bytes(data[off:off+len(expected)]) != expected:
                return False
        _check_routines(data, patched=enabled)
        return True
    return False


def is_applied(path, strict=False, include_legacy=False):
    try:
        with open(path, 'rb') as stream:
            data = stream.read()
            return _verify(data) or (include_legacy and any(_verify(data, legacy=v) for v in (1, 2, 3)))
    except OSError:
        if strict:
            raise
        return False
    except (ValueError, IndexError, struct.error):
        return False


def apply(path):
    try:
        with open(path, 'rb') as stream:
            data = bytearray(stream.read())
        if _verify(data):
            return dict(success=True, message='动画及辐射伤害归属补丁已存在', patches_applied=0)
        pe, count, table, (sa, fa), base, sizeoff, sections = _layout(data)
        if base != 0x400000 or struct.unpack_from('<I', data, pe+8)[0] != 0x3BDF544E:
            raise ValueError('不支持的游戏镜像')
        section = next((s for s in sections if s[0] == SECTION_NAME), None)
        if section:
            if not any(_verify(data, enabled, legacy) for enabled, legacy in ((False,False),(True,1),(False,1),(True,2),(False,2),(True,3),(False,3))):
                raise ValueError('伤害归属补丁节损坏或入口冲突')
            _, _, rva, rs, raw, _ = section
        else:
            for site, original in payload.HOOKS.values():
                original = bytes.fromhex(original)
                off = _va_offset(data, site)
                if bytes(data[off:off+len(original)]) != original:
                    raise ValueError('伤害归属入口签名不匹配: 0x%08X' % site)
            _check_routines(data)
            if len(data) != max(s[4]+s[3] for s in sections if s[3]):
                raise ValueError('拒绝带 overlay 的镜像')
            rva = _align(max(s[2]+max(s[1],s[3]) for s in sections), sa)
            raw = _align(len(data), fa)
        code, entries = payload.build(base+rva)
        blob = code + MARKER
        if section:
            if len(blob) > rs: raise ValueError('伤害归属补丁节空间不足')
            data[raw:raw+rs] = blob.ljust(rs, b'\0')
        else:
            virtual_size = 0xF008  # Transient context at section + 0xF000.
            rs = _align(len(blob), fa)
            header = table + count*40
            if header+40 > min(s[4] for s in sections if s[3]):
                raise ValueError('PE 节表空间不足')
            data.extend(b'\0'*(raw-len(data)) + blob + b'\0'*(rs-len(blob)))
            struct.pack_into('<8sIIIIIIHHI',data,header,SECTION_NAME,virtual_size,rva,rs,raw,0,0,0,0,0xE0000020)
            struct.pack_into('<H',data,pe+6,count+1)
            struct.pack_into('<I',data,sizeoff,_align(rva+virtual_size,sa))
        for kind,(site,original) in payload.HOOKS.items():
            original = bytes.fromhex(original)
            off = _va_offset(data,site)
            data[off:off+len(original)] = b'\xe9'+struct.pack('<i',entries[kind]-site-5)+b'\x90'*(len(original)-5)
        struct.pack_into('<I',data,pe+24+64,pe_checksum(data,pe+24+64))
        replace_verified(path,data,is_applied)
        return dict(success=True,message='已安装动画及辐射伤害归属补丁',patches_applied=len(payload.HOOKS))
    except Exception as exc:
        return dict(success=False,message=str(exc),patches_applied=0,retryable=transient_error(exc))


def remove(path):
    try:
        data = bytearray(Path(path).read_bytes())
        legacy = next((v for v in (0, 1, 2, 3) if _verify(data, legacy=v)), None)
        if legacy is None:
            raise ValueError('伤害归属补丁缺失或损坏，拒绝撤销')
        for site, original in payload.HOOKS.values():
            off = _va_offset(data, site)
            original = bytes.fromhex(original)
            data[off:off+len(original)] = original
        checksum = _layout(data)[0] + 24 + 64
        struct.pack_into('<I', data, checksum, pe_checksum(data, checksum))
        replace_verified(path, data, lambda p, strict=False: _verify(Path(p).read_bytes(), False, legacy))
        return dict(success=True, message='动画及辐射伤害归属补丁已关闭')
    except Exception as exc:
        return dict(success=False,message=str(exc),retryable=transient_error(exc))
