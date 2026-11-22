from pathlib import Path
p=Path('vxl_ai_editor/build_release.py');s=p.read_text(encoding='utf-8')
start=s.index("config_text = ''')") if "config_text = '''" in s else -1
print('config start',start)
