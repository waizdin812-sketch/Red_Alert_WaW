"""Building-granted per-house BuildLimit additions, NPSE 359."""
import struct
from pathlib import Path
from .fix_rng import _layout, _align, _va_offset
from .ini_auto_loading_payload import X86, pe_checksum
from .patch_io import replace_verified, transient_error
from . import build_limit_bonus_payload as payload
NAME='build_limit_bonus'
SECTION_NAME=b'.blbonus'
# Each site reads a Type.BuildLimit with its house still available.
SITES={
0x4f7fc4:('edi','ebp','esi'),0x4f8015:('edi','ebp','cmp'),
0x4f808f:('edi','ebp','eax'),0x4f80ae:('edi','ebp','eax'),
0x4f812a:('ebx','stack','eax'),0x4f81be:('edi','ebp','esi'),
0x4f820f:('edi','ebp','cmp'),0x4f8289:('edi','ebp','esi'),
0x4f82da:('edi','ebp','cmp'),
0x50b3f3:('esi','ebp','edi'),0x50b479:('esi','ebp','eax'),
0x50b498:('esi','ebp','eax'),0x50b50a:('esi','ebp','esi'),
0x50b525:('esi','ebp','edi'),0x50b5f9:('esi','ebp','edi'),
0x50b648:('esi','ebp','ecx'),0xb9d7d1:('esi','ebp','edi'),
0xb9d821:('esi','ebp','ecx'),0xc2e0c1:('esi','ebp','ecx'),
0xc2e12c:('edi','ebp','cmp'),0xc2e190:('esi','ebp','ecx'),
}
REG={'eax':0,'ecx':1,'edx':2,'ebx':3,'esp':4,'ebp':5,'esi':6,'edi':7}
HOOKS={}
for site,(typ,house,dest) in SITES.items():
 opcode=bytes([0x3b,0x80+REG[typ]]) if dest=='cmp' else bytes([0x8b,0x80+REG[dest]*8+REG[typ]])
 HOOKS[site]=(str(site),opcode+bytes.fromhex('b8030000'))
CONTEXT_SIGNATURES={0x4f7fca:bytes.fromhex('85f67f34'),0x50b3f9:bytes.fromhex('85ff7f2e'),0x713157:bytes.fromhex('8985b8030000')}

def build_payload(base):
 image=bytearray(payload.IMAGE)
 for off in payload.META['relocs']:
  struct.pack_into('<I',image,off,struct.unpack_from('<I',image,off)[0]+base-payload.META['image_base'])
 x=X86(base);x.emit(image);entries={}
 for site,(typ,house,dest) in SITES.items():
  entries[str(site)]=base+len(x.code)
  x.emit(bytes.fromhex('9c60'))
  # pushad stores EDI, ESI, EBP, original ESP, EBX, EDX, ECX, EAX.
  if house=='stack':x.emit(bytes.fromhex('ff742434')) # native stack+10, plus 36
  else:x.emit(bytes([0x50+REG[house]]))
  x.emit(bytes([0x50+REG[typ]]));x.call(base+payload.META['exports']['effective_limit']);x.emit(bytes.fromhex('83c408'))
  if dest=='cmp':
   # CMP original EAX against effective limit, return its flags.
   x.emit(bytes.fromhex('3944241c9c5a89542420'))
  else:x.emit(bytes.fromhex('894424')+bytes([(7-REG[dest])*4]))
  x.emit(bytes.fromhex('619d'));x.jump(site+6)
 x.emit(b'WAW_BUILD_LIMIT_BONUS_V1'+bytes([0]))
 return x.finish()[0],entries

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
            raise ValueError('BuildLimit bonus调用上下文不匹配: %08X' % site)


def is_applied(path, strict=False):
    try: return _verify(Path(path).read_bytes())
    except OSError:
        if strict: raise
        return False
    except (ValueError, IndexError, struct.error): return False


def apply(path):
    try:
        data = bytearray(Path(path).read_bytes())
        if _verify(data): return dict(success=True, patches_applied=0, message='BuildLimit bonus修复已安装')
        section = _section(data)
        if section and not _verify(data, False): raise ValueError('BuildLimit bonus补丁已损坏或入口冲突')
        for site, (_, original) in HOOKS.items():
            off = _va_offset(data, site)
            if bytes(data[off:off+len(original)]) != original: raise ValueError('BuildLimit bonus入口签名不匹配: %08X' % site)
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
        return dict(success=True, patches_applied=len(HOOKS), message='已安装BuildLimit bonus修复')
    except Exception as exc:
        return dict(success=False, patches_applied=0, message=str(exc), retryable=transient_error(exc))


def remove(path):
    try:
        data = bytearray(Path(path).read_bytes())
        if not _verify(data): raise ValueError('BuildLimit bonus补丁缺失或损坏，拒绝撤销')
        for site, (_, original) in HOOKS.items():
            off = _va_offset(data,site)
            data[off:off+len(original)] = original
        pe = _layout(data)[0]
        struct.pack_into('<I',data,pe+24+64,pe_checksum(data,pe+24+64))
        replace_verified(path,data,lambda p, strict=False: _verify(Path(p).read_bytes(),False))
        return dict(success=True,message='BuildLimit bonus修复已关闭')
    except Exception as exc:
        return dict(success=False,message=str(exc),retryable=transient_error(exc))
