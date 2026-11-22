from pathlib import Path
p=Path('vxl_ai_editor/ui_smoke_test2.py');s=p.read_text(encoding='utf-8');s=s.replace("w.key.setText(os.environ['OPENAI_API_KEY']);",'');s=s.replace("w.prompt.setPlainText('只回复：VXL AI Editor UI 测试成功');", "w.prompt.setPlainText('只回复：VXL AI Editor UI test passed');")
p.write_text(s,encoding='utf-8')
# Put test key into the local release config for the actual full-path smoke test, not into source or packaged template.
import os
cfg=Path(os.environ['LOCALAPPDATA'])/'VXL_AI_Editor'/'release_smoke'/'config.toml';cfg.parent.mkdir(parents=True,exist_ok=True)
cfg.write_text('''model = "gpt-6.1-sol"\nmodel_provider = "tokenadvent"\napi_key = "'''+os.environ['OPENAI_API_KEY']+'''"\napproval_policy = "never"\nsandbox_mode = "danger-full-access"\n[model_providers.tokenadvent]\nname = "TokenAdvent"\nbase_url = "https://tokenadvent.com/v1"\nenv_key = "OPENAI_API_KEY"\nwire_api = "responses"\nrequires_openai_auth = false\n''',encoding='utf-8')
