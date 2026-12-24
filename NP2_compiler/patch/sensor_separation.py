"""Optional independent underwater detection for the verified NPSE 359 image."""
import struct
from pathlib import Path
from . import sensor_separation_payload as payload
from .fix_rng import _layout, _align, _va_offset
from .ini_auto_loading_payload import X86, pe_checksum
from .patch_io import replace_verified, transient_error

NAME = 'sensor_separation'
SECTION_NAME = b'.sonar'
# Return address -> saved target register, coordinate-subobject adjustment.
CONSUMERS = {
    0x4AE650: (4, 0), 0x4D9A5C: (0, 0),
    0x692567: (4, 0), 0x6926C1: (0, 0),
    0x6F4F2C: (4, 0), 0x6F4FD8: (4, 0),
    0x6F7DD9: (4, 0), 0x6FBB65: (4, 0),
    0x6FC274: (8, 0), 0x703956: (4, 0x9C),
    0x7039F8: (4, 0), 0x707999: (8, 0), 0x6DA43A: (4, 0),
}
HOOKS = {
    0x4870D0: ('query', bytes.fromhex('8b54240433c0')),
    0x7142F5: ('config', bytes.fromhex('8985f0050000')),
    0x7113EA: ('init', bytes.fromhex('889e9d0c0000')),
    0x4D8802: ('adjacent', bytes.fromhex('8a889d0c0000')),
    0x70D420: ('object_player', bytes.fromhex('a14c3da800')),
    0x70D460: ('object_house', bytes.fromhex('83ec0c568b742414')),
}

# Caller context is part of the ABI: saved-register mappings are image-specific.
CONTEXT_SIGNATURES = {
    0x4AE630: bytes.fromhex('8b50308b01528d54242052ff504850b9e8f78700e8e7700b008bc8e8808afdff84c074478b068bce'),
    0x4D9A3C: bytes.fromhex('cfff524850b9e8f78700e8e5bc08008b8e1c0200008b51308bc852e874d6faff84c0740232db8b06'),
    0x692547: bytes.fromhex('8b48308d44241c51508bceff524850b9e8f78700e8d031edff8bc8e8694bdfff84c074148b168bce'),
    0x6926A1: bytes.fromhex('8b42308b17508d44241850ff524850b9e8f78700e87630edff8bc8e80f4adfff84c074148b178bcf'),
    0x6F4F0C: bytes.fromhex('f802752aa14c3da80085c0742139861c02000074198b4830518bcfe8a421d9ff84c0750a8b168bce'),
    0x6F4FB8: bytes.fromhex('8b42308b16508d44241850ff524850b9e8f78700e85f07e7ff8bc8e8f820d9ff84c075108b8f1c02'),
    0x6F7DB9: bytes.fromhex('8b48308d44242451508bceff524850b9e8f78700e85ed9e6ff8bc8e8f7f2d8ff84c075148b8f1c02'),
    0x6FBB45: bytes.fromhex('8b42308b16508d44241450ff524850b9e8f78700e8d29be6ff8bc8e86bb5d8ff84c075108b8f1c02'),
    0x6FC254: bytes.fromhex('4500516a018bcdff506883f80575408b961c0200008bcf8b423050e85caed8ff84c0752b6aff8bce'),
    0x703936: bytes.fromhex('668944241a8b4424185152b9e8f7870089442420e8511ee6ff8bc8e87a37d8ff84c00f8450ffffff'),
    0x7039D8: bytes.fromhex('2418894424188b51308d4424185250b9e8f78700e8af1de6ff8bc8e8d836d8ff84c0740d5fb80300'),
    0x707979: bytes.fromhex('cdff524850b9e8f78700e8a8dde5ff8b8e1c0200008b51308bc852e837f7d7ff84c07404885c2424'),
    0x6DA41A: bytes.fromhex('308d4c242c528b10518bc8ff524850b9e8f78700e8fdb2e8ff8bc8e896ccdaff84c07402b30184db'),
    0x454509: bytes.fromhex('668944241e8b44241c5152b9e8f7870089442424e87e1211008bc8e8a72b030084c0746b5fb80300'),
}


def build_payload(base, *, previous=False):
    image = bytearray(payload.IMAGE)
    for off in payload.META['relocs']:
        value = struct.unpack_from('<I', image, off)[0]
        struct.pack_into('<I', image, off, value + base - payload.META['image_base'])
    for off in payload.META['absolute_calls']:
        value = struct.unpack_from('<I', image, off)[0]
        struct.pack_into('<I', image, off, (value - base + payload.META['image_base']) & 0xFFFFFFFF)
    x = X86(base)
    x.emit(image)
    detect = base + payload.META['exports']['detect']
    entries = {}
    entries['query'] = base + len(x.code)
    x.emit(bytes.fromhex('9c608b442424'))  # flags, pushad, native return address
    for i, (ret, _) in enumerate(CONSUMERS.items()):
        x.emit(b'\x3d' + struct.pack('<I', ret))
        x.branch(bytes.fromhex('0f84'), 'consumer%d' % i)
    x.emit(bytes.fromhex('619d') + HOOKS[0x4870D0][1])
    x.jump(0x4870D6)
    for i, (ret, (offset, adjust)) in enumerate(CONSUMERS.items()):
        x.label('consumer%d' % i)
        x.emit(bytes.fromhex('8b4424') + bytes([offset]))
        if adjust: x.emit(b'\x2d' + struct.pack('<I', adjust))
        x.branch(b'\xe9', 'detect')
    x.label('detect')
    x.emit(bytes.fromhex('8b4c24288b542418525150'))  # cell, house, target
    x.call(detect)
    x.emit(bytes.fromhex('83c40c8944241c619dc20400'))
    entries['config'] = base + len(x.code)
    x.emit(HOOKS[0x7142F5][1] + bytes.fromhex('9c60535655'))
    x.call(base + payload.META['exports']['load_config'])
    x.emit(bytes.fromhex('83c40c619d'))
    x.jump(0x7142FB)
    entries['init'] = base + len(x.code)
    x.emit(bytes.fromhex('c786f40d000000000000') + HOOKS[0x7113EA][1])
    x.jump(0x7113F0)
    entries['adjacent'] = base + len(x.code)
    # EAX is detector type; ESI is the cloaked target. Preserve all registers.
    x.emit(bytes.fromhex('9c60'))
    x.emit(bytes.fromhex('8b168bceff928400000080b8690d000000'))
    x.branch(bytes.fromhex('0f84'), 'adjacent_land')
    # Saved EDI is detector; saved ESI is target. Check this detector only.
    x.emit(bytes.fromhex('ff3424ff742408'))
    x.call(base + payload.META['exports']['detect_from'])
    x.emit(bytes.fromhex('83c40885c0'))
    x.branch(bytes.fromhex('0f84'), 'adjacent_no')
    x.emit(bytes.fromhex('619d'))
    x.jump(0x4D8825)
    x.label('adjacent_no')
    x.emit(bytes.fromhex('619d'))
    x.jump(0x4D8819)
    x.label('adjacent_land')
    x.emit(bytes.fromhex('619d') + HOOKS[0x4D8802][1])
    x.jump(0x4D8808)
    x.emit(b'WAW_SONAR_V1\0')
    for name in ('object_player', 'object_house'):
        entries[name] = base + len(x.code)
        x.emit(bytes.fromhex('9c60'))
        x.emit(bytes.fromhex('8b01ff908400000080b8690d000000'))
        x.branch(bytes.fromhex('0f84'), name + '_native')
        if name == 'object_player':
            x.emit(bytes.fromhex('a14c3da800'))
        else:
            x.emit(bytes.fromhex('8b442428'))
        x.emit(bytes.fromhex('85c0'))
        x.branch(bytes.fromhex('0f84'), name + '_empty')
        x.emit(bytes.fromhex('8b40306a0050ff742420'))
        x.call(detect)
        x.emit(bytes.fromhex('83c40c8944241c619d'))
        x.emit(bytes.fromhex('c3') if name == 'object_player' else bytes.fromhex('c20400'))
        x.label(name + '_native')
        site = 0x70D420 if name == 'object_player' else 0x70D460
        x.emit(bytes.fromhex('619d') + HOOKS[site][1])
        x.jump(site + len(HOOKS[site][1]))
        x.label(name + '_empty')
        x.emit(bytes.fromhex('c744241c00000000619d'))
        x.emit(bytes.fromhex('c3') if name == 'object_player' else bytes.fromhex('c20400'))
    return x.finish()[0], entries


def _jump(site, target, original):
    return b'\xe9' + struct.pack('<i', target-site-5) + b'\x90'*(len(original)-5)


def _section(data):
    layout = _layout(data)
    if layout[4] != 0x400000 or struct.unpack_from('<I', data, layout[0]+8)[0] != 0x3BDF544E:
        raise ValueError('不支持的游戏镜像')
    return next((s for s in layout[6] if s[0] == SECTION_NAME), None)


def _verify(data, enabled=True, *, previous=False):
    _check_context(data)
    section = _section(data)
    if not section: return False
    _, vs, va, rs, raw, _ = section
    blob, entries = build_payload(0x400000+va, previous=previous)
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
            raise ValueError('反潜调用上下文签名不匹配: %08X' % site)


def is_applied(path, strict=False):
    try: return _verify(Path(path).read_bytes())
    except OSError:
        if strict: raise
        return False
    except (ValueError, IndexError, struct.error): return False


def apply(path):
    try:
        data = bytearray(Path(path).read_bytes())
        if _verify(data): return dict(success=True, patches_applied=0, message='反隐反潜分离已安装')
        section = _section(data)
        if section and not _verify(data, False):
            from . import sensor_separation_legacy as legacy
            if not (_verify(data, previous=True) or _verify(data, False, previous=True)
                    or legacy._verify(data) or legacy._verify(data,False)):
                raise ValueError('反潜补丁已损坏或入口冲突')
            for site,(_,original) in HOOKS.items():
                off=_va_offset(data,site);data[off:off+len(original)]=original
        for site, (_, original) in HOOKS.items():
            off = _va_offset(data, site)
            if bytes(data[off:off+len(original)]) != original: raise ValueError('反潜入口签名不匹配: %08X' % site)
        pe, count, table, (sa, fa), base, sizeoff, sections = _layout(data)
        if section:
            rva = section[2]
            blob,_=build_payload(base+rva)
            header=next(table+i*40 for i,item in enumerate(sections) if item[0]==SECTION_NAME)
            if len(blob)>section[3]:
                rva=_align(max(s[2]+max(s[1],s[3]) for s in sections),sa)
                raw=_align(len(data),fa)
                blob,_=build_payload(base+rva);rs=_align(len(blob),fa)
                data.extend(bytes(raw-len(data))+blob+bytes(rs-len(blob)))
                struct.pack_into('<IIII',data,header+8,len(blob),rva,rs,raw)
                struct.pack_into('<I',data,sizeoff,_align(rva+len(blob),sa))
            else:
                raw=section[4];data[raw:raw+section[3]]=blob+bytes(section[3]-len(blob))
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
        return dict(success=True, patches_applied=len(HOOKS), message='已安装反隐反潜分离')
    except Exception as exc:
        return dict(success=False, patches_applied=0, message=str(exc), retryable=transient_error(exc))


def remove(path):
    try:
        data = bytearray(Path(path).read_bytes())
        if not _verify(data): raise ValueError('反潜补丁缺失或损坏，拒绝撤销')
        for site, (_, original) in HOOKS.items():
            off = _va_offset(data,site)
            data[off:off+len(original)] = original
        pe = _layout(data)[0]
        struct.pack_into('<I',data,pe+24+64,pe_checksum(data,pe+24+64))
        replace_verified(path,data,lambda p, strict=False: _verify(Path(p).read_bytes(),False))
        return dict(success=True,message='反隐反潜分离已关闭')
    except Exception as exc:
        return dict(success=False,message=str(exc),retryable=transient_error(exc))
