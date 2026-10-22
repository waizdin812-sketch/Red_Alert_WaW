import re,json,hashlib
from pathlib import Path
p=Path('Ares/small_Ares/gamemd.disasm.txt')
text=p.read_text(errors='ignore').splitlines()
fields=['000006C0','000006C4','000006DB','0000068D','00000674','000002B4','000005A4','00000E3C','00000E40','00000E44','00000E48','00000E4C','00000D28','00000D29','00000D2D','00000D6A','00000C94']
out={'disasm_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'records':{}}
for f in fields:
 hits=[]
 for i,l in enumerate(text):
  if f in l.upper():
   m=re.search(r'\s([0-9A-F]{8}):',l)
   if m: hits.append({'va':'0x'+m.group(1),'line':l.strip()})
 out['records'][f]=hits
Path('zizouqi/evidence/engine/gamemd-infantry-field-usage.json').write_text(json.dumps(out,indent=2),encoding='utf-8')
print(json.dumps({k:len(v) for k,v in out['records'].items()},indent=2))
