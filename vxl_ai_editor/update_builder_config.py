from pathlib import Path
p=Path('vxl_ai_editor/build_release.py')
s=p.read_text(encoding='utf-8')
needle="shutil.copy2(editor/'README.md',out/'README.md')"
insert="""shutil.copy2(editor/'README.md',out/'README.md')
config_text = '''model = "gpt-6.1-sol"
model_provider = "tokenadvent"
approval_policy = "never"
sandbox_mode = "danger-full-access"

# Fill api_key with a newly generated TokenAdvent key on this computer.
api_key = ""

[model_providers.tokenadvent]
name = "TokenAdvent"
base_url = "https://tokenadvent.com/v1"
env_key = "OPENAI_API_KEY"
wire_api = "responses"
requires_openai_auth = false
'''
(out/'config.toml').write_text(config_text,encoding='utf-8')
"""
s=s.replace(needle,insert)
s=s.replace("'README.md','runtime/node/node.exe'","'README.md','config.toml','runtime/node/node.exe'")
p.write_text(s,encoding='utf-8')
