"""NPSE #359 ground tactics and AITrigger priority, with no INI dependency."""
import struct
from pathlib import Path
from . import ai_trigger_modify_payload as payload
from .fix_rng import _layout, _align, _va_offset
from .ini_auto_loading_payload import pe_checksum
from .patch_io import replace_verified, transient_error

NAME='ai_trigger_modify'
SECTION_NAME=b'.aitrig'
MARKER=b'WAW_AI_TRIGGER_MODIFY_V2\0'
HOOKS = {
    0x45032D: ('factory_hook', bytes.fromhex('e84eba0a00')),
    0x702E4E: ('loss_hook', bytes.fromhex('8a889f0c0000')),
    0x7360C0: ('hook', bytes.fromhex('83ec2053555657')),
    0x51BAB0: ('infantry_hook', bytes.fromhex('83ec0c55568bf1')),
    0x6FCDB0: ('unit_target_hook', bytes.fromhex('83ec0c5356')),
    0x51B1F0: ('infantry_target_hook', bytes.fromhex('53568bf157')),
    0x6EB7B7: ('team_route_hook', bytes.fromhex('8b166a038bce')),
    0x6F0C6C: ('weight_hook', bytes.fromhex('8bf88a442413')),
}
# Guard both native continuations and their register/stack contracts.
CONTEXT = {
    0x450332: bytes.fromhex('8bf83bfb0f848e000000'),
    0x702E54: bytes.fromhex('84c90f859c03000085ff'),
    0x6EB7BD: bytes.fromhex(
        'ff92740200008b066a006a018bceff90e80100008b166a008bceff92c8030000'
        '8b066a016a008bceff90800400008b86b40200008b4f403bc1740f85c0750b'
        '8b16518bceff92c80300008b068bceff502c83f802'),
    0x6F0C4B: bytes.fromhex('8b5424208b4424145552508bcee8c3dad2ff3c017555dd86b8000000e894520d00'),
    0x6F0C72: bytes.fromhex('81ff88130000751e'),
}

def _check_context(data):
    for site, signature in CONTEXT.items():
        off = _va_offset(data,site)
        if data[off:off+len(signature)] != signature:
            raise ValueError(f'AI dispatch signature mismatch: {site:08X}')

def _image(base):
    image=bytearray(payload.IMAGE)
    delta=base-payload.META['image_base']
    for off in payload.META['relocs']:
        struct.pack_into('<I',image,off,(struct.unpack_from('<I',image,off)[0]+delta)&0xffffffff)
    for off in payload.META.get('absolute_calls',()):
        displacement=struct.unpack_from('<i',image,off)[0]
        struct.pack_into('<i',image,off,displacement-delta)
    return bytes(image)

def _jump(site,base,name,original):
    return b'\xe9'+struct.pack('<i',base+payload.META['exports'][name]-site-5)+b'\x90'*(len(original)-5)

def _verify(data):
    layout=_layout(data)
    _check_context(data)
    if layout[4]!=0x400000 or struct.unpack_from('<I',data,layout[0]+8)[0]!=0x3BDF544E:return False
    for name,vs,va,rs,raw,_ in layout[6]:
        if name!=SECTION_NAME:continue
        image=bytearray(_image(layout[4]+va))
        jam_off=payload.META['exports']['jam_enabled']
        current_flag=struct.unpack_from('<I',data,raw+jam_off)[0]
        if current_flag not in (0,1):return False
        image[jam_off:jam_off+4]=b'\0'*4
        blob=bytes(image)+MARKER
        actual=bytearray(data[raw:raw+len(blob)])
        if len(actual)>=jam_off+4:actual[jam_off:jam_off+4]=b'\0'*4
        if vs!=len(blob) or bytes(actual)!=blob:return False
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
        if _verify(data):return dict(success=True,message='AI behavior patch already installed',patches_applied=0)
        pe,count,table,(sa,fa),base,sizeoff,sections=_layout(data)
        if base!=0x400000 or struct.unpack_from('<I',data,pe+8)[0]!=0x3BDF544E:raise ValueError('Unsupported game image')
        for name,vs,va,rs,raw,_ in sections:
            if name!=SECTION_NAME:continue
            blob=_image(base+va)+MARKER
            if vs!=len(blob):raise ValueError('请用 NP2Compiler 从基准镜像重新导出新版电脑玩家行为修复')
            flag=payload.META['exports']['jam_enabled']
            if data[raw+flag] in (0,1):
                blob=blob[:flag]+data[raw+flag:raw+flag+1]+blob[flag+1:]
            if bytes(data[raw:raw+len(blob)])!=blob:raise ValueError('AI payload is damaged')
            for site,(entry,original) in HOOKS.items():
                off=_va_offset(data,site)
                if bytes(data[off:off+len(original)])!=original:raise ValueError('AI hook conflicts with another patch')
                data[off:off+len(original)]=_jump(site,base+va,entry,original)
            struct.pack_into('<I',data,pe+24+64,pe_checksum(data,pe+24+64))
            replace_verified(path,data,is_applied)
            return dict(success=True,message='AI behavior patch re-enabled',patches_applied=len(HOOKS))
        if any(s[0] in (SECTION_NAME,b'.aicover') for s in sections):raise ValueError('Conflicting or damaged AI patch; restore original game image first')
        for site,(_,original) in HOOKS.items():
            off=_va_offset(data,site)
            if bytes(data[off:off+len(original)])!=original:raise ValueError('AI hook signature mismatch: %08X'%site)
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
        return dict(success=True,message='AI behavior patch installed',patches_applied=len(HOOKS))
    except Exception as exc:return dict(success=False,message=str(exc),patches_applied=0,retryable=transient_error(exc))

def remove(path):
    """Disable only our verified hooks, preserving all other patch sections."""
    try:
        data=bytearray(Path(path).read_bytes())
        if not _verify(data):raise ValueError('AI patch missing or damaged; refusing removal')
        for site,(_,original) in HOOKS.items():
            off=_va_offset(data,site);data[off:off+len(original)]=original
        checksum=_layout(data)[0]+24+64
        struct.pack_into('<I',data,checksum,pe_checksum(data,checksum))
        def disabled(p,strict=False):
            b=Path(p).read_bytes()
            return all(b[_va_offset(b,s):_va_offset(b,s)+len(o)]==o for s,(_,o) in HOOKS.items())
        replace_verified(path,data,disabled)
        return dict(success=True,message='AI behavior patch disabled')
    except Exception as exc:return dict(success=False,message=str(exc),retryable=transient_error(exc))
