"""Reversible infantry shield prototype for NPSE 359."""
import hashlib
import struct
from pathlib import Path
from . import infantry_shield_payload as payload
from .fix_rng import _layout, _align, _va_offset
from .ini_auto_loading_payload import pe_checksum
from .patch_io import replace_verified, transient_error

NAME='infantry_Shield'
SECTION_NAME=b'.ishield'
MARKER=b'WAW_INFANTRY_SHIELD_V1\0'
HOOKS={0x521b00:('save_hook',bytes.fromhex('8b44240c8b4c24088b542404')),0x521aec:('load_hook',bytes.fromhex('5f5e5bc20800')),0x52473a:('config_hook',bytes.fromhex('e8c1f5ffff')),0x5f5456:('damage_hook',bytes.fromhex('8b0f85c9750c')),0x5f55ee:('after_hook',bytes.fromhex('8b466c8b7c2434')),0x55afb0:('frame_hook',bytes.fromhex('83ec288b1540cdab00'))}

def _image(base, source=None):
    if source is None:source=payload
    image=bytearray(source.IMAGE)
    delta=base-source.META['image_base']
    for off in source.META['relocs']:
        struct.pack_into('<I',image,off,(struct.unpack_from('<I',image,off)[0]+delta)&0xffffffff)
    return bytes(image)

def _jump(site,base,name,original):
    return b'\xe9'+struct.pack('<i',base+payload.META['exports'][name]-site-5)+b'\x90'*(len(original)-5)

def _verify(data):
    layout=_layout(data)
    if layout[4]!=0x400000 or struct.unpack_from('<I',data,layout[0]+8)[0]!=0x3BDF544E:return False
    for name,vs,va,rs,raw,_ in layout[6]:
        if name!=SECTION_NAME:continue
        blob=_image(layout[4]+va)+MARKER
        if vs!=len(blob) or bytes(data[raw:raw+len(blob)])!=blob:return False
        return all(bytes(data[_va_offset(data,site):_va_offset(data,site)+len(original)])==_jump(site,layout[4]+va,entry,original) for site,(entry,original) in HOOKS.items())
    return False

def is_applied(path,strict=False):
    try:return _verify(Path(path).read_bytes())
    except OSError:
        if strict:raise
        return False
    except (ValueError,IndexError,struct.error):return False

def apply(path):
    try:
        data=bytearray(Path(path).read_bytes())
        if _verify(data):return dict(success=True,message='Infantry shield patch already installed',patches_applied=0)
        pe,count,table,(sa,fa),base,sizeoff,sections=_layout(data)
        if base!=0x400000 or struct.unpack_from('<I',data,pe+8)[0]!=0x3BDF544E:raise ValueError('Unsupported game image')
        for name,vs,va,rs,raw,_ in sections:
            if name!=SECTION_NAME:continue
            blob=_image(base+va)+MARKER
            if bytes(data[raw:raw+len(blob)])!=blob:
                from . import infantry_shield_legacy_payload as legacy
                old_blob=_image(base+va,legacy)+MARKER
                if vs!=len(old_blob) or bytes(data[raw:raw+len(old_blob)])!=old_blob:
                    raise ValueError('Infantry shield payload is damaged')
                if len(blob)>rs:raise ValueError('Updated shield payload exceeds reserved section')
                for site,(entry,original) in HOOKS.items():
                    off=_va_offset(data,site)
                    old_jump=b'\xe9'+struct.pack('<i',base+va+legacy.META['exports'][entry]-site-5)+b'\x90'*(len(original)-5)
                    if bytes(data[off:off+len(original)]) not in (original,old_jump):
                        raise ValueError('Infantry shield hook conflicts with another patch')
                    data[off:off+len(original)]=original
                data[raw:raw+rs]=blob+bytes(rs-len(blob))
                header=next(table+i*40 for i,s in enumerate(sections) if s[0]==SECTION_NAME)
                struct.pack_into('<I',data,header+8,len(blob))
            for site,(entry,original) in HOOKS.items():
                off=_va_offset(data,site)
                if bytes(data[off:off+len(original)])!=original:raise ValueError('Infantry shield hook conflicts with another patch')
                data[off:off+len(original)]=_jump(site,base+va,entry,original)
            struct.pack_into('<I',data,pe+24+64,pe_checksum(data,pe+24+64))
            replace_verified(path,data,is_applied)
            return dict(success=True,message='Infantry shield patch re-enabled',patches_applied=len(HOOKS))
        if any(s[0] in (SECTION_NAME,) for s in sections):raise ValueError('Conflicting or damaged Infantry shield patch; restore original game image first')
        for site,(_,original) in HOOKS.items():
            off=_va_offset(data,site)
            if bytes(data[off:off+len(original)])!=original:raise ValueError('Infantry shield hook signature mismatch: %08X'%site)
        rva=_align(max(s[2]+max(s[1],s[3]) for s in sections),sa);raw=_align(len(data),fa)
        blob=_image(base+rva)+MARKER;rs=_align(len(blob),fa);header=table+count*40
        if header+40>min(s[4] for s in sections if s[3]):raise ValueError('No space in PE section table')
        data.extend(bytes(raw-len(data))+blob+bytes(rs-len(blob)))
        struct.pack_into('<8sIIIIIIHHI',data,header,SECTION_NAME,len(blob),rva,rs,raw,0,0,0,0,0xe0000020)
        struct.pack_into('<H',data,pe+6,count+1);struct.pack_into('<I',data,sizeoff,_align(rva+len(blob),sa))
        for site,(entry,original) in HOOKS.items():
            off=_va_offset(data,site);data[off:off+len(original)]=_jump(site,base+rva,entry,original)
        struct.pack_into('<I',data,pe+24+64,pe_checksum(data,pe+24+64))
        replace_verified(path,data,is_applied)
        return dict(success=True,message='Infantry shield patch installed',patches_applied=len(HOOKS))
    except Exception as exc:return dict(success=False,message=str(exc),patches_applied=0,retryable=transient_error(exc))

def remove(path):
    """Disable only our verified hooks, preserving all other patch sections."""
    try:
        data=bytearray(Path(path).read_bytes())
        if not _verify(data):raise ValueError('Infantry shield patch missing or damaged; refusing removal')
        for site,(_,original) in HOOKS.items():
            off=_va_offset(data,site);data[off:off+len(original)]=original
        def disabled(p,strict=False):
            b=Path(p).read_bytes()
            return all(b[_va_offset(b,s):_va_offset(b,s)+len(o)]==o for s,(_,o) in HOOKS.items())
        replace_verified(path,data,disabled)
        return dict(success=True,message='Infantry shield patch disabled')
    except Exception as exc:return dict(success=False,message=str(exc),retryable=transient_error(exc))


