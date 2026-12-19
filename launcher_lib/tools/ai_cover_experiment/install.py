"""Build a reversible isolated experiment; never overwrite unrelated resources."""
import argparse, hashlib, json, struct, sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
import pefile
from launcher_lib.core.patch.fix_rng import _layout,_align,_va_offset
from launcher_lib.core.patch.ini_auto_loading_payload import pe_checksum
from launcher_lib.utils.basereader import MixReader

def patch_exe(data,dll):
    data=bytearray(data); pe=pefile.PE(data=dll)
    assert not hasattr(pe,'DIRECTORY_ENTRY_IMPORT'), 'payload must be self contained'
    hdr,count,table,(sa,fa),base,sizeoff,sections=_layout(data)
    assert base==0x400000 and not any(s[0]==b'.aicover' for s in sections)
    off=_va_offset(data,0x7360c0);assert data[off:off+7]==bytes.fromhex('83ec2053555657')
    rva=_align(max(s[2]+max(s[1],s[3]) for s in sections),sa);newbase=base+rva
    pe.relocate_image(newbase)
    blob=pe.get_memory_mapped_image()[0:pe.OPTIONAL_HEADER.SizeOfImage]
    exports={s.name.decode():s.address for s in pe.DIRECTORY_ENTRY_EXPORT.symbols}
    raw=_align(len(data),fa);rs=_align(len(blob),fa);header=table+count*40
    assert header+40<=min(s[4] for s in sections if s[3])
    data.extend(bytes(raw-len(data))+blob+bytes(rs-len(blob)))
    struct.pack_into('<8sIIIIIIHHI',data,header,b'.aicover',len(blob),rva,rs,raw,0,0,0,0,0xe0000020)
    struct.pack_into('<H',data,hdr+6,count+1);struct.pack_into('<I',data,sizeoff,_align(rva+len(blob),sa))
    data[off:off+7]=b'\xe9'+struct.pack('<i',newbase+exports['hook']-0x7360c5)+b'\x90\x90'
    struct.pack_into('<I',data,hdr+24+64,pe_checksum(data,hdr+24+64))
    return bytes(data),dict(base=newbase,stats=newbase+exports['stats'],regroup_stats=newbase+exports['regroup_stats'],target_stats=newbase+exports['target_stats'],kite_stats=newbase+exports['kite_stats'])

def ai_patch(original):
    text=original.decode('latin1');import re,configparser
    parser=configparser.ConfigParser(strict=False,interpolation=None);parser.read_string(text)
    def add(section,line):
        nonlocal text
        pat=r'(?mi)^(\['+re.escape(section)+r'\][^\r\n]*\r?\n)'
        match=re.search(pat,text);assert match,section
        end=re.search(r'(?m)^\[',text[match.end():]);pos=match.end()+end.start() if end else len(text)
        text=text[:pos]+line+'\r\n'+text[pos:]
    for section,id in [('TaskForces','WAWUK50F'),('ScriptTypes','WAWUK50S'),('TeamTypes','WAWUK50T')]:
        numeric=[int(k) for k in parser[section] if k.isdigit()];add(section,f'{max(numeric)+1}={id}')
    template=next(v for v in parser['AITriggerTypes'].values() if ',APOCAT02A,Africans,' in v)
    values=template.split(',');values[0]='WAW Ukraine 50 Apocalypse Cover';values[1]='WAWUK50T';values[2]='Ukraine';values[3]='8';values[4]='1';values[5]='NATECH';values[7:10]=['500.000000','500.000000','500.000000'];values[15:18]=['1','1','1']
    add('AITriggerTypes','WAWUK50C='+','.join(values));add('AITriggerTypesEnable','WAWUK50C=yes')
    exact=configparser.ConfigParser(strict=False,interpolation=None);exact.optionxform=str;exact.read_string(original.decode('latin1'))
    team=dict(exact['APOCAT02A']);team.update(Name='WAW Ukraine 50 Apocalypse Cover',House='Ukraine',TaskForce='WAWUK50F',Script='WAWUK50S',Max='1',Priority='50',Full='yes',Recruiter='no',AreTeamMembersRecruitable='no')
    text+='\r\n[WAWUK50F]\r\nName=WAW 50 Apocalypse\r\n0=50,APOC\r\nGroup=-1\r\n[WAWUK50S]\r\nName=WAW Cohesive attack\r\n0=49,0\r\n1=0,5\r\n2=0,1\r\n3=6,1\r\n[WAWUK50T]\r\n'+'\r\n'.join(k+'='+v for k,v in team.items())+'\r\n'
    check=configparser.ConfigParser(strict=False,interpolation=None);check.read_string(text);assert check['WAWUK50F']['0']=='50,APOC'
    return text.encode('latin1')

def mix_replace(data,name,replacement):
    mix=MixReader(data);key=mix.filename_to_key(name);body=bytearray();rows=[]
    for e in mix.entries:
        b=replacement if e.hash==key else mix.read(e);rows.append(struct.pack('<III',e.hash,len(body),len(b)));body+=b
    result=bytes(4)+struct.pack('<HI',len(rows),len(body))+b''.join(rows)+body
    verify=MixReader(result);assert verify.extract_raw(name)==replacement
    for e in mix.entries:
        if e.hash!=key:assert mix.read(e)==verify.read(verify.hash_map[e.hash])
    return result

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('target',type=Path);args=ap.parse_args();target=args.target.resolve()
    backup=target/'.ai-cover-backup';backup.mkdir(exist_ok=False)
    exe=(target/'gamemd.exe').read_bytes();mix=(target/'expandmd99.mix').read_bytes()
    (backup/'gamemd.exe').write_bytes(exe);(backup/'expandmd99.mix').write_bytes((target/'expandmd99.mix').read_bytes())
    import psutil
    if any(p.info['exe'] and Path(p.info['exe']).resolve()==target/'gamemd.exe' for p in psutil.process_iter(['exe'])):
        raise RuntimeError('Close the target game before installing')
    patched,info=patch_exe(exe,Path(__file__).with_name('cover.dll').read_bytes())
    reader=MixReader(mix);ai=ai_patch(reader.extract_raw('aimd.ini'));newmix=mix_replace(mix,'aimd.ini',ai)
    # Replace atomically: clone MIX files may be hardlinks to the live project.
    for name,b in [('gamemd.exe',patched),('expandmd99.mix',newmix)]:
        p=target/(name+'.aicover.tmp');p.write_bytes(b);p.replace(target/name)
    info.update(target=str(target),backup=str(backup),exe_sha256=hashlib.sha256(patched).hexdigest(),mix_sha256=hashlib.sha256(newmix).hexdigest())
    (target/'ai-cover-experiment.json').write_text(json.dumps(info,indent=2));print(json.dumps(info))
