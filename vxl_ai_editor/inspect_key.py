import os
from pathlib import Path
p=Path(os.environ['LOCALAPPDATA'])/'VXL_AI_Editor'/'release_smoke'/'config.toml'
for l in p.read_text(encoding='utf8').splitlines():
 if l.startswith('api_key'): print(l.split('=',1)[1].strip()[:12], 'len',len(l.split('=',1)[1].strip().strip('"')))
