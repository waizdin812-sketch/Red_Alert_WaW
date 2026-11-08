import hashlib, json, struct, zipfile
from pathlib import Path
import pefile
root = Path(__file__).resolve().parents[4]
out = {}
for rel in ['gamemd.exe', 'YURI.exe', 'CnCNet-Spawner-NP2.dll', 'Ares/old_dll/CnCNet-Spawner_1.39.dll']:
    p = root / rel
    data = p.read_bytes()
    pe = pefile.PE(data=data)
    row = {'sha256': hashlib.sha256(data).hexdigest(), 'size': len(data)}
    hooks = []
    for s in pe.sections:
        if s.Name.rstrip(b'\0') != b'.syhks00':
            continue
        for off in range(s.PointerToRawData, s.PointerToRawData+s.SizeOfRawData, 16):
            address, size, ptr = struct.unpack_from('<III', data, off)
            if ptr:
                name = pe.get_string_at_rva(ptr-pe.OPTIONAL_HEADER.ImageBase).decode('ascii', 'replace')
                hooks.append({'address': hex(address), 'size': size, 'name': name})
    row['hook_count'] = len(hooks)
    row['relevant_hooks'] = [h for h in hooks if any(w in h['name'].lower() for w in ['crc', 'sync', 'exception', 'mpdebug']) or 0x4ca430 <= int(h['address'],16) < 0x4ca573 or 0x64dea0 <= int(h['address'],16) < 0x650a89]
    if rel == 'gamemd.exe':
        row['factory_bytes'] = pe.get_data(0x4ca430-pe.OPTIONAL_HEADER.ImageBase, 0x32).hex()
    out[rel] = row
out['exceptions'] = []
for archive in sorted((root/'docs/RE/1108').glob('*.zip')):
    with zipfile.ZipFile(archive) as z:
        for n in z.namelist():
            if 'except' not in Path(n).name.lower() or not n.lower().endswith('.txt'):
                continue
            text = z.read(n).decode('utf-8', 'replace')
            lines = text.splitlines()
            out['exceptions'].append({'archive': archive.name, 'name': n, 'evidence': [l for l in lines if any(s in l.upper() for s in ['004CA458','0064FFCC','0064CCBF','0064736D','0064CCBA','ECX:','ECX='])]})
(Path(__file__).parent/'launch_path_result.json').write_text(json.dumps(out,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(out,ensure_ascii=False,indent=2))
