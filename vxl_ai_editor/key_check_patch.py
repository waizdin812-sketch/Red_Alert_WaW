from pathlib import Path
p=Path('vxl_ai_editor/app.py');s=p.read_text(encoding='utf-8')
s=s.replace('        api_key = config.get("api_key", "").strip()\n        if api_key:\n            env.insert("OPENAI_API_KEY", api_key)', '        api_key = config.get("api_key", "").strip()\n        if api_key:\n            env.insert("OPENAI_API_KEY", api_key)\n        if not api_key:\n            QtCore.QTimer.singleShot(0, lambda: self.event.emit({"kind":"error", "text":"config.toml 中的 api_key 为空，请先填写本机 API Key。"}))')
p.write_text(s,encoding='utf-8')
