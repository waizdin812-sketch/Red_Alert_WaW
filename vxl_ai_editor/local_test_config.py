from pathlib import Path
import os
p=Path(os.environ['LOCALAPPDATA'])/'VXL_AI_Editor'/'release_smoke'/'config.toml'
Path('vxl_ai_editor/config.toml').write_bytes(p.read_bytes())
