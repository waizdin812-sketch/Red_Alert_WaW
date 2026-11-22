from pathlib import Path
source=Path('skills/vxl-normal-reset/SKILL.md').read_bytes().decode('utf-8')
for name in ['vxl_ai_editor/skill/SKILL.md','dist/VXL_AI_Editor/skill/SKILL.md']:
 p=Path(name);p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(source.encode('utf-8'))
print('restored UTF-8 copies',len(source))
