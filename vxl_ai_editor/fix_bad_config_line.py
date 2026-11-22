from pathlib import Path
p=Path('vxl_ai_editor/app.py');s=p.read_text(encoding='utf-8')
lines=s.splitlines()
for i,line in enumerate(lines):
 if 'QTimer.singleShot(0, lambda:' in line:
  lines[i]='            QtCore.QTimer.singleShot(0, lambda: self.event.emit({"kind":"error", "text":"api_key is empty in config.toml"}))'
p.write_text('\n'.join(lines)+'\n',encoding='utf-8')
