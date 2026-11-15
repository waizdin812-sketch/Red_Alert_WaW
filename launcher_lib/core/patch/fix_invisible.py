"""Track the actual sensor cell in FootClass's serialized unused DWORD +574.

No object-size/save-format changes. Tagged coordinates distinguish old saves'
unused bytes. Existing pre-patch ghost cells cannot be reconstructed safely.
"""
import os
import struct
import hashlib
from .fix_rng import _layout, _align, _va_offset
from .ini_auto_loading_payload import X86, pe_checksum
from .patch_io import replace_verified, transient_error

NAME = 'fix_invisible'
SECTION_NAME = b'.invfix\0'
FIELD = 0x574
ACTIVE = 0xA000A000
EMPTY = 0xB000B000
MASK = 0xF000F000
CELL_MASK = 0x0FFF0FFF
HOOKS = {
    'init': (0x4D345D, bytes.fromhex('C7 06 94 8C 7E 00')),
    'add': (0x4DE839, bytes.fromhex('8B EF F7 DD 8B C5')),
    'remove': (0x4DE9C9, bytes.fromhex('8B EF F7 DD 8B F5')),
}
SENSOR_ROUTINES = (
    (0x4DE7B0, 0x4DE93C, '62db2324d0b5fba030a7d6e4d657112d53a5635603c8422707b647e8067af432'),
    (0x4DE940, 0x4DEADC, 'bccaf64e2ced6337dacb84a0d147a15e93b902bd82deca5db7ba626553c842bb'),
)


def _check_sensor_routines(data, patched=False):
    for start, end, expected in SENSOR_ROUTINES:
        off = _va_offset(data, start)
        routine = bytearray(data[off:off + end - start])
        if patched:
            for site, original in HOOKS.values():
                if start <= site < end:
                    routine[site-start:site-start+len(original)] = original
        if hashlib.sha256(routine).hexdigest() != expected:
            raise ValueError('反隐函数体签名不匹配: 0x%08X' % start)


def build_payload(base):
    x = X86(base)
    entries = {}
    for name, (site, original) in HOOKS.items():
        entries[name] = base + len(x.code)
        if name == 'init':
            x.emit(b'\xc7\x86' + struct.pack('<II', FIELD, EMPTY))
        else:
            x.emit(b'\x9c\x50')  # preserve flags/eax; resolved CellStruct is now esp+40
            if name == 'add':
                x.emit(b'\x8b\x44\x24\x40\x0d' + struct.pack('<I', ACTIVE))
                x.emit(b'\x89\x86' + struct.pack('<I', FIELD))
            else:
                x.emit(b'\x8b\x86' + struct.pack('<I', FIELD))
                x.emit(b'\x3d' + struct.pack('<I', EMPTY))
                x.branch(b'\x0f\x84', 'remove_empty')
                x.emit(b'\x25' + struct.pack('<I', MASK))
                x.emit(b'\x3d' + struct.pack('<I', ACTIVE))
                x.branch(b'\x0f\x85', 'remove_legacy')
                x.emit(b'\x8b\x86' + struct.pack('<I', FIELD))
                x.emit(b'\x25' + struct.pack('<I', CELL_MASK))
                x.emit(b'\x89\x44\x24\x40')
                x.label('remove_legacy')
                x.emit(b'\xc7\x86' + struct.pack('<II', FIELD, EMPTY))
            x.emit(b'\x58\x9d')
        x.emit(original)
        x.branch(b'\xe9', name + '_return')
        x.labels[name + '_return'] = site + len(original) - base
    x.label('remove_empty')
    x.emit(b'\x58\x9d')
    x.branch(b'\xe9', 'remove_exit')
    x.labels['remove_exit'] = 0x4DEAD3 - base
    x.emit(b'WAW_INVISIBLE_V1\0')
    return x.finish()[0], entries


def _verify(data):
    layout = _layout(data)
    for name, vs, va, rs, raw, header in layout[6]:
        if name != SECTION_NAME.rstrip(b'\0'):
            continue
        payload, entries = build_payload(layout[4] + va)
        if bytes(data[raw:raw+len(payload)]) != payload:
            return False
        for kind, (site, original) in HOOKS.items():
            off = _va_offset(data, site)
            expected = b'\xe9' + struct.pack('<i', entries[kind] - site - 5) + b'\x90' * (len(original)-5)
            if bytes(data[off:off+len(original)]) != expected:
                return False
        _check_sensor_routines(data, patched=True)
        return True
    return False


def is_applied(path, strict=False):
    try:
        with open(path, 'rb') as stream:
            return _verify(stream.read())
    except OSError:
        if strict:
            raise
        return False
    except (ValueError, struct.error, IndexError):
        return False


def apply(path):
    try:
        with open(path, 'rb') as stream:
            data = bytearray(stream.read())
        if _verify(data):
            return dict(success=True, message='反隐残留补丁已存在', patches_applied=0)
        pe, count, table, (sa, fa), base, sizeoff, sections = _layout(data)
        if base != 0x400000 or struct.unpack_from('<I', data, pe+8)[0] != 0x3BDF544E:
            raise ValueError('不支持的游戏镜像')
        if any(s[0] == SECTION_NAME.rstrip(b'\0') for s in sections):
            raise ValueError('反隐补丁节已损坏，拒绝重复注入')
        for site, original in HOOKS.values():
            off = _va_offset(data, site)
            if data[off:off+len(original)] != original:
                raise ValueError('反隐入口签名不匹配: 0x%08X' % site)
        _check_sensor_routines(data)
        rva = _align(max(s[2]+max(s[1],s[3]) for s in sections), sa)
        raw = _align(len(data), fa)
        payload, entries = build_payload(base+rva)
        rs = _align(len(payload), fa)
        header = table + count*40
        if header+40 > min(s[4] for s in sections if s[3]):
            raise ValueError('PE 节表空间不足')
        data.extend(b'\0'*(raw-len(data)) + payload + b'\0'*(rs-len(payload)))
        struct.pack_into('<8sIIIIIIHHI',data,header,SECTION_NAME,len(payload),rva,rs,raw,0,0,0,0,0x60000020)
        struct.pack_into('<H',data,pe+6,count+1)
        struct.pack_into('<I',data,sizeoff,_align(rva+len(payload),sa))
        for kind,(site,original) in HOOKS.items():
            off=_va_offset(data,site)
            data[off:off+len(original)] = b'\xe9'+struct.pack('<i',entries[kind]-site-5)+b'\x90'*(len(original)-5)
        struct.pack_into('<I',data,pe+24+64,pe_checksum(data,pe+24+64))
        replace_verified(path,data,is_applied)
        return dict(success=True,message='已写入反隐残留修复补丁',patches_applied=len(HOOKS))
    except Exception as exc:
        return dict(success=False,message=str(exc),patches_applied=0,retryable=transient_error(exc))
