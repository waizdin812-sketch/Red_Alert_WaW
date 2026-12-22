"""Play a type-specific EVA voice when a unit reaches veteran rank."""
import struct
from pathlib import Path
from . import promoted_sound_payload as payload
from .fix_rng import _align, _layout, _va_offset
from .ini_auto_loading_payload import pe_checksum
from .patch_io import replace_verified, transient_error

NAME='promoted_sound'; SECTION_NAME=b'.promsnd'; IMAGE_BASE=0x400000
SITE=0x702FF5; ORIGINAL=bytes.fromhex('8B 07 8B CF FF'); MARKER=b'WAW_PROMOTED_SOUND_V1\0'
def _image(base):
    image=bytearray(payload.IMAGE); delta=base-payload.META['image_base']
    for o in payload.META['relocs']: struct.pack_into('<I',image,o,(struct.unpack_from('<I',image,o)[0]+delta)&0xffffffff)
    return bytes(image)+MARKER
def _hook(base):
    target=base+payload.META['exports']['promoted_sound_hook']; return b'\xE9'+struct.pack('<i',target-SITE-5)+b'\x90'*(len(ORIGINAL)-5)
def _section(data):
    layout=_layout(data)
    if layout[4]!=IMAGE_BASE or struct.unpack_from('<I',data,layout[0]+8)[0]!=0x3BDF544E: raise ValueError('不支持的 NPSE 2.0 #359 镜像')
    return layout,next((s for s in layout[6] if s[0]==SECTION_NAME),None)
def _verify(data,enabled=True):
    layout,section=_section(data)
    if not section:return False
    _,size,rva,raw_size,raw,_=section; blob=_image(layout[4]+rva)
    if size!=len(blob) or raw_size<len(blob) or bytes(data[raw:raw+len(blob)])!=blob:return False
    off=_va_offset(data,SITE); return bytes(data[off:off+len(ORIGINAL)])==(_hook(layout[4]+rva) if enabled else ORIGINAL)
def is_applied(path,strict=False):
    try:return _verify(Path(path).read_bytes())
    except OSError:
        if strict:raise
        return False
    except (ValueError,IndexError,struct.error):return False
def apply(path):
    try:
        data=bytearray(Path(path).read_bytes())
        if _verify(data):return {'success':True,'patches_applied':0,'message':'PromotedSound 补丁已安装'}
        layout,section=_section(data); off=_va_offset(data,SITE)
        if bytes(data[off:off+len(ORIGINAL)])!=ORIGINAL:raise ValueError('PromotedSound Hook 签名不匹配')
        pe,count,table,(sa,fa),base,sizeoff,sections=layout
        if len(data)!=max(s[4]+s[3] for s in sections if s[3]):raise ValueError('拒绝修改带 overlay 的镜像')
        rva=_align(max(s[2]+max(s[1],s[3]) for s in sections),sa); raw=_align(len(data),fa); blob=_image(base+rva); rs=_align(len(blob),fa)
        header=table+count*40
        if header+40>min(s[4] for s in sections if s[3]):raise ValueError('PE 节表空间不足')
        data.extend(bytes(raw-len(data))+blob+bytes(rs-len(blob)))
        struct.pack_into('<8sIIIIIIHHI',data,header,SECTION_NAME,len(blob),rva,rs,raw,0,0,0,0,0xE0000020); struct.pack_into('<H',data,pe+6,count+1); struct.pack_into('<I',data,sizeoff,_align(rva+len(blob),sa))
        off=_va_offset(data,SITE); data[off:off+len(ORIGINAL)]=_hook(base+rva); struct.pack_into('<I',data,pe+24+64,pe_checksum(data,pe+24+64)); replace_verified(path,data,is_applied)
        return {'success':True,'patches_applied':1,'message':'已安装 PromotedSound 补丁'}
    except Exception as exc:return {'success':False,'patches_applied':0,'message':str(exc),'retryable':transient_error(exc)}
