from .patch_io import transient_error
"""Static INI autoload payload for the verified NPSE 357/359 image."""
import os, struct, tempfile
from . import ini_auto_loading_payload as payload

NAME = "ini_auto_loading"
HOOK_VA = 0x004FB64B
EXPECTED_HOOK = bytes.fromhex("E8 50 EB FC FF")
AI_HOOK_VA = 0x004501AF
AI_EXPECTED_HOOK = bytes.fromhex("E8 EC 9F 07 00")
SECTION_NAME = b".aloini\0"
SECTION_CHARACTERISTICS = 0xE0000020
MARKER = b"AutoLoadUnit\0"
EXPECTED_TIMESTAMP = 0x3BDF544E
CODE_SIGNATURES = {
    0x004DE630: bytes.fromhex('56 57 8B 7C 24 0C 8B F1 57 E8 32 20 23 00'),
    0x004CA1A0: bytes.fromhex('83 EC 0C 33 D2 B8 36 00 00 00 56 8B'),
    0x00528A10: bytes.fromhex('83 EC 0C 33 C0 53 55 57 8B 7C 24 28'),
    0x004733A0: bytes.fromhex('56 8B 74 24 08 57 8B F9 85 F6 74 7E'),
    0x00710470: bytes.fromhex('56 8B 74 24 08 85 F6 74 1E 8B 06 8B'),
}

def _layout(data):
    if len(data) < 64 or data[:2] != b'MZ': raise ValueError('invalid DOS header')
    pe = struct.unpack_from('<I', data, 0x3c)[0]
    if pe < 64 or pe + 24 > len(data): raise ValueError('truncated PE header')
    if data[pe:pe+4] != b'PE\0\0': raise ValueError('invalid PE')
    n = struct.unpack_from('<H', data, pe+6)[0]; opt = pe+24
    if struct.unpack_from('<H', data, pe+4)[0] != 0x14c: raise ValueError('x86 required')
    optional_size = struct.unpack_from('<H', data, pe+20)[0]
    if optional_size < 96 or opt + optional_size > len(data): raise ValueError('truncated optional header')
    if struct.unpack_from('<H', data, opt)[0] != 0x10b: raise ValueError('PE32 required')
    table = opt + optional_size
    headers_size = struct.unpack_from('<I', data, opt+60)[0]
    if not 0 < n < 96 or table + n*40 > min(headers_size, len(data)):
        raise ValueError('invalid section table')
    sa, fa = struct.unpack_from('<II', data, opt+32)
    if not sa or not fa or sa & (sa-1) or fa & (fa-1) or sa < fa:
        raise ValueError('invalid section alignment')
    sections=[]
    for i in range(n):
        o=table+i*40; sections.append((bytes(data[o:o+8]), *struct.unpack_from('<IIII',data,o+8), o))
    raw_ranges = []
    virtual_ranges = []
    for _, vs, va, rs, raw, _ in sections:
        if va % sa or va + max(vs, rs) > 0xFFFFFFFF:
            raise ValueError('invalid virtual section range')
        if max(vs, rs): virtual_ranges.append((va, va+max(vs, rs)))
        if rs:
            if raw < headers_size or raw % fa or rs % fa or raw+rs > len(data):
                raise ValueError('invalid raw section range')
            raw_ranges.append((raw, raw+rs))
    for ranges in (sorted(raw_ranges), sorted(virtual_ranges)):
        if any(a[1] > b[0] for a, b in zip(ranges, ranges[1:])):
            raise ValueError('overlapping sections')
    return pe,n,table,struct.unpack_from('<II',data,opt+32),struct.unpack_from('<I',data,opt+28)[0],opt+56,sections

def _off(data, va, size=1):
    l=_layout(data); rva=va-l[4]
    for _,vs,va0,rs,raw,_ in l[6]:
        if va0 <= rva and rva+size <= va0+rs and raw+rva-va0+size <= len(data): return raw+rva-va0
    raise ValueError('unmapped VA')

def is_applied(path, strict=False):
    try:
        with open(path,'rb') as stream: data=bytearray(stream.read())
        o=_off(data,HOOK_VA,5)
        if data[o:o+1] != b'\xe9': return False
        l=_layout(data); rel=struct.unpack_from('<i', data, o+1)[0]
        if l[4] != 0x400000 or struct.unpack_from('<I',data,l[0]+8)[0] != EXPECTED_TIMESTAMP:
            return False
        for va, expected in CODE_SIGNATURES.items():
            offset = _off(data, va, len(expected))
            if data[offset:offset+len(expected)] != expected: return False
        target=HOOK_VA+5+rel-l[4]
        for name,vs,va0,rs,raw,header in l[6]:
            if name.rstrip(b'\0') == SECTION_NAME.rstrip(b'\0'):
                expected, labels=payload.build_stub(l[4]+va0, with_metadata=True)
                ai=_off(data, AI_HOOK_VA, 5)
                ai_target=AI_HOOK_VA+5+struct.unpack_from('<i', data, ai+1)[0]
                return (target == va0 and vs == len(expected) and rs >= vs
                        and data[ai] == 0xE9 and ai_target == l[4]+va0+labels['ai_factory']
                        and struct.unpack_from('<I',data,header+36)[0] == SECTION_CHARACTERISTICS
                        and bytes(data[raw:raw+vs]) == expected)
        return False
    except OSError:
        if strict: raise
        return False
    except (ValueError, struct.error): return False

def apply(path):
    result={'success':False,'message':'','patches_applied':0}
    if not path or not os.path.isfile(path): result['message']='gamemd.exe 不存在'; return result
    if is_applied(path): return {'success':True,'message':'INI 自动加载补丁已存在','patches_applied':0}
    path = os.fspath(path)
    tmp = None
    try:
        with open(path,'rb') as stream: data=bytearray(stream.read())
        l=_layout(data); hook=_off(data,HOOK_VA,5)
        if struct.unpack_from('<I', data, l[0]+8)[0] != EXPECTED_TIMESTAMP:
            result['message']='INI 自动加载补丁仅支持已验证的 NPSE 357/359 镜像'; return result
        if bytes(data[hook:hook+5]) != EXPECTED_HOOK: result['message']='INI 自动加载 Hook 校验失败'; return result
        ai=_off(data, AI_HOOK_VA, 5)
        if data[ai:ai+5] != AI_EXPECTED_HOOK:
            raise ValueError('AI 工厂出厂位置已修改，无法安全安装自动装载补丁')
        _,n,table,(sa,fa),base,sizeoff,sections=l
        if base != 0x400000 or not sa or not fa or sa & (sa-1) or fa & (fa-1):
            raise ValueError('unsupported image base or alignment')
        if any(s[0].rstrip(b'\0') == SECTION_NAME.rstrip(b'\0') for s in sections):
            raise ValueError('existing autoload section is not a verified installation')
        if max(s[4]+s[3] for s in sections) != len(data):
            raise ValueError('overlay or truncated section data')
        for va, expected in CODE_SIGNATURES.items():
            offset=_off(data,va,len(expected))
            if data[offset:offset+len(expected)] != expected:
                raise ValueError('native function signature mismatch at 0x%08X' % va)
        new_rva=(max(s[2]+max(s[1],s[3]) for s in sections)+sa-1)//sa*sa; raw=(len(data)+fa-1)//fa*fa
        stub, labels=payload.build_stub(base+new_rva, with_metadata=True)
        raw_size=(len(stub)+fa-1)//fa*fa
        data.extend(b'\0'*(raw-len(data))); data.extend(stub+b'\0'*(raw_size-len(stub)))
        header_end = min(struct.unpack_from('<I',data,l[0]+24+60)[0],
                         min(x[4] for x in sections if x[3]))
        if table+n*40+40 > header_end: raise ValueError('section table has no room')
        if any(data[table+n*40:table+n*40+40]): raise ValueError('new section header space is occupied')
        o=table+n*40; struct.pack_into('<8sIIIIIIHHI',data,o,SECTION_NAME,len(stub),new_rva,raw_size,raw,0,0,0,0,SECTION_CHARACTERISTICS)
        struct.pack_into('<H',data,l[0]+6,n+1); struct.pack_into('<I',data,sizeoff,(new_rva+len(stub)+sa-1)//sa*sa)
        data[hook:hook+5]=b'\xe9'+struct.pack('<i',base+new_rva-(HOOK_VA+5))
        data[ai:ai+5]=b'\xe9'+struct.pack('<i',base+new_rva+labels['ai_factory']-(AI_HOOK_VA+5))
        checksum_offset=l[0]+24+64
        struct.pack_into('<I',data,checksum_offset,payload.pe_checksum(data,checksum_offset))
        descriptor, tmp = tempfile.mkstemp(prefix='.autoload-', suffix='.tmp',
                                          dir=os.path.dirname(os.path.abspath(path)))
        with os.fdopen(descriptor,'wb') as f:f.write(data)
        if not is_applied(tmp): raise ValueError('written payload verification failed')
        os.replace(tmp,path)
        return {'success':True,'message':'已写入 INI 自动加载补丁','patches_applied':1}
    except Exception as e:
        result['retryable'] = transient_error(e)
        if tmp is not None and os.path.exists(tmp):
            try: os.remove(tmp)
            except OSError: pass
        result['message']=f'INI 自动加载补丁失败: {e}'; return result
