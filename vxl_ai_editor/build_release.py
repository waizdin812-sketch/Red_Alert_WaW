from pathlib import Path
import shutil, subprocess, sys
root=Path(__file__).resolve().parent.parent
editor=root/'vxl_ai_editor'
staging=editor/'release_build'
work=editor/'release_work'
target=root/'dist'/'VXL_AI_Editor'
runtime=target/'runtime'
if not runtime.exists():
    raise RuntimeError(f'Bundled runtime is missing: {runtime}')
subprocess.run([sys.executable,'-m','PyInstaller','--noconfirm','--clean','--onedir','--windowed','--name','VXL_AI_Editor','--distpath',str(staging),'--workpath',str(work),str(editor/'app.py')],check=True)
out=staging/'VXL_AI_Editor'
(out/'skill').mkdir(exist_ok=True)
(out/'runtime'/'node').mkdir(parents=True,exist_ok=True)
(out/'runtime'/'node_modules'/'@openai').mkdir(parents=True,exist_ok=True)
shutil.copy2(editor/'skill'/'SKILL.md',out/'skill'/'SKILL.md')
# Keep the existing, fully bundled runtime. It is the only runtime used by the app.
shutil.copytree(runtime,out/'runtime',dirs_exist_ok=True)
shutil.copy2(editor/'README.md',out/'README.md')
shutil.copy2(editor/'config.toml',out/'config.toml')

# Build Codex expects to run under its own bundled Node, independent of PATH.
codex_cmd = out/'runtime'/'codex.cmd'
codex_cmd.write_text('@echo off\r\n"%~dp0node\\node.exe" "%~dp0node_modules\\@openai\\codex\\bin\\codex.js" %*\r\n', encoding='ascii')
print('release:',out)
for req in ['VXL_AI_Editor.exe','skill/SKILL.md','runtime/node/node.exe','config.toml','runtime/codex.cmd','runtime/node_modules/@openai/codex/bin/codex.js','runtime/node_modules/@openai/codex/node_modules/@openai/codex-win32-x64/vendor']:
 p=out/req
 assert p.exists(),f'missing {p}'
 print('OK',req)

# Publish the verified onedir package to the requested standalone location.
target.mkdir(parents=True,exist_ok=True)
for item in out.iterdir():
 destination=target/item.name
 if item.is_dir():
  shutil.copytree(item,destination,dirs_exist_ok=True)
 else:
  shutil.copy2(item,destination)
print('published:',target)
