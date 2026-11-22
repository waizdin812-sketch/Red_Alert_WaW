from pathlib import Path
import os
text='''model = "gpt-6.1-sol"
model_provider = "tokenadvent"
approval_policy = "never"
sandbox_mode = "danger-full-access"

[model_providers.tokenadvent]
name = "TokenAdvent"
base_url = "https://tokenadvent.com/v1"
env_key = "OPENAI_API_KEY"
wire_api = "responses"
requires_openai_auth = false
'''
Path(os.environ['CODEX_HOME'],'config.toml').write_text(text,encoding='utf-8')
