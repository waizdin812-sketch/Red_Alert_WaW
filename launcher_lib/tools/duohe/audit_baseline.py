"""Read-only PE audit; all outputs and exact baseline backups stay here."""
import hashlib
import json
import platform
from pathlib import Path
import pefile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def sha(data):
    return hashlib.sha256(data).hexdigest()


def inspect(path):
    raw = path.read_bytes()
    pe = pefile.PE(data=raw)
    base = pe.OPTIONAL_HEADER.ImageBase
    imports = [{'dll': e.dll.decode(), 'name': x.name.decode() if x.name else f'ordinal:{x.ordinal}',
                'iat_va': hex(x.address)} for e in getattr(pe, 'DIRECTORY_ENTRY_IMPORT', []) for x in e.imports]
    exports = {x.name.decode():hex(base+x.address) for x in getattr(getattr(pe, 'DIRECTORY_ENTRY_EXPORT', None), 'symbols', []) if x.name}
    hooks = []
    for sec in pe.sections:
        if sec.Name.rstrip(b'\0') != b'.syhks00':
            continue
        import struct
        data = sec.get_data()
        for off in range(0, len(data)-15, 16):
            address, length, name, reserved = struct.unpack_from('<IIII', data, off)
            if name:
                hooks.append({'game_va':hex(address), 'length':length,
                              'name':pe.get_string_at_rva(name-base).decode('ascii')})
    return {'path':str(path.relative_to(ROOT)), 'size':len(raw), 'sha256':sha(raw),
            'machine':hex(pe.FILE_HEADER.Machine), 'image_base':hex(base),
            'entry_va':hex(base+pe.OPTIONAL_HEADER.AddressOfEntryPoint),
            'sections':[{'name':s.Name.rstrip(b'\0').decode(), 'va':hex(base+s.VirtualAddress),
                         'virtual_size':s.Misc_VirtualSize, 'raw_size':s.SizeOfRawData,
                         'characteristics':hex(s.Characteristics)} for s in pe.sections],
            'imports':imports, 'exports':exports, 'hooks':hooks}


def main():
    source = ROOT/'gamemd.exe'
    data = source.read_bytes()
    backup = HERE/'backup'/f'gamemd.{sha(data)}.exe.bak'
    backup.parent.mkdir(exist_ok=True)
    if not backup.exists():
        with backup.open('xb') as stream:
            stream.write(data)
    assert backup.read_bytes() == data
    binaries = [inspect(ROOT/n) for n in ['gamemd.exe','CnCNet-Spawner-NP2.dll','Fuck_RE.dll','ddraw.dll','Syringe.exe'] if (ROOT/n).exists()]
    summary = {'status':'baseline-only-not-a-multicore-build','host':platform.platform(),
               'backup':str(backup.relative_to(ROOT)), 'backup_verified':True,'binaries':binaries,
               'limits':['Import presence does not prove runtime thread usage.',
                         'A disabled affinity restriction does not parallelize game simulation.',
                         'No runtime profile collected by this audit.']}
    (HERE/'baseline.json').write_text(json.dumps(summary,indent=2,ensure_ascii=False)+'\n')
    print(json.dumps({'backup':summary['backup'], 'binaries':[{'path':b['path'],'sha256':b['sha256'],
         'hook_count':len(b['hooks']), 'threading_imports':[x['name'] for x in b['imports'] if any(k in x['name'] for k in ['Thread','CriticalSection','Interlocked','WaitFor','Event'])]} for b in binaries]},indent=2))

if __name__ == '__main__':
    main()
