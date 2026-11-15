"""Stage a signature-verified prototype in the isolated fixture only."""
import sys,struct,json,hashlib
from pathlib import Path
import pefile,psutil
r=Path(__file__).resolve().parents[1];sys.path.insert(0,str(r))
from launcher_lib.core.patch.fix_rng import _layout,_align,_va_offset
from launcher_lib.core.patch.ini_auto_loading_payload import pe_checksum
c=Path(json.loads((r/'.temp/animation_damage_record/runtime.json').read_text())['clone'])
assert c!=r and c.name.startswith('waw-animation-damage-test-')
assert not any(p.info['exe'] and Path(p.info['exe']).parent==c for p in psutil.process_iter(['exe']))
data=bytearray((r/'gamemd.exe').read_bytes())
hooks={0x51f6e0:('deploy_hook','5153568bf1'),0x5236b3:('type_constructor_hook','c786f80d0000ffffffff'),0x52473f:('config_hook','b0015f5e5d')}
for site,(name,expected) in hooks.items():
 off=_va_offset(data,site);assert data[off:off+len(bytes.fromhex(expected))]==bytes.fromhex(expected),(hex(site),data[off:off+12].hex())
pe,count,table,(sa,fa),base,sizeoff,sections=_layout(data)
rva=_align(max(s[2]+max(s[1],s[3]) for s in sections),sa);newbase=base+rva
p=pefile.PE(str(r/'.temp/infantry-deploy/mobile.dll'));assert not hasattr(p,'DIRECTORY_ENTRY_IMPORT');p.relocate_image(newbase)
blob=p.get_memory_mapped_image();blob+=bytes(p.OPTIONAL_HEADER.SizeOfImage-len(blob));exports={s.name.decode():newbase+s.address for s in p.DIRECTORY_ENTRY_EXPORT.symbols}
raw=_align(len(data),fa);rs=_align(len(blob),fa);header=table+count*40;assert header+40<=min(s[4] for s in sections if s[3])
data.extend(bytes(raw-len(data))+blob+bytes(rs-len(blob)))
struct.pack_into('<8sIIIIIIHHI',data,header,b'.mobdep',len(blob),rva,rs,raw,0,0,0,0,0xe0000020)
struct.pack_into('<H',data,pe+6,count+1);struct.pack_into('<I',data,sizeoff,_align(rva+len(blob),sa))
for site,(name,expected) in hooks.items():
 off=_va_offset(data,site);n=len(bytes.fromhex(expected));data[off:off+n]=b'\xe9'+struct.pack('<i',exports[name]-site-5)+b'\x90'*(n-5)
struct.pack_into('<I',data,pe+24+64,pe_checksum(data,pe+24+64))
t=c/'gamemd.exe.mobile.tmp';t.write_bytes(data);t.replace(c/'gamemd.exe')
(r/'.temp/infantry-deploy/staged.json').write_text(json.dumps(dict(clone=str(c),exports=exports,sha256=hashlib.sha256(data).hexdigest())))
print('Prototype staged in isolated clone')

