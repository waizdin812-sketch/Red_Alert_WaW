"""Record static launcher identities without executing either launcher."""
import argparse,hashlib,json
from pathlib import Path
import pefile

def audit(root):
    root=Path(root); result={'files':{},'lcf':{}}
    for name in ('YURI.exe','Ra2md.exe','gamemd.exe','Syringe.exe'):
        path=root/name
        if not path.is_file():continue
        pe=pefile.PE(str(path)); result['files'][name]={
            'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),
            'image_base':hex(pe.OPTIONAL_HEADER.ImageBase),
            'imports':[d.dll.decode(errors='replace') for d in pe.DIRECTORY_ENTRY_IMPORT],
            'size':path.stat().st_size}
    for path in root.glob('*.lcf'):
        raw=path.read_bytes();result['lcf'][path.name]={'sha256':hashlib.sha256(raw).hexdigest(),
            'text':raw.decode('utf-8',errors='replace')}
    result['limitations']=['Static PE/import and LCF evidence only; no launcher execution.',
        'YURI LCF RUN line names gamemd.exe but does not establish its complete runtime child command line.',
        'Imports do not prove loaded modules, patches, or multiplayer behavior.']
    return result

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--root',default='.');p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    r=audit(a.root)
    with a.output.open('x',encoding='utf-8') as f:json.dump(r,f,indent=2)
    print(a.output)
