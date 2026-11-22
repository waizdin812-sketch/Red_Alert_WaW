import sys
sys.path.insert(0,'vxl_ai_editor')
from app import *
from pathlib import Path
app=QtWidgets.QApplication([]);w=Window();print('runtime',RUNTIME);print('exe',RUNTIME/'node_modules'/'@openai'/'codex'/'node_modules'/'@openai'/'codex-win32-x64'/'vendor'/'x86_64-pc-windows-msvc'/'bin'/'codex.exe');print((RUNTIME/'node_modules'/'@openai'/'codex'/'node_modules'/'@openai'/'codex-win32-x64'/'vendor'/'x86_64-pc-windows-msvc'/'bin'/'codex.exe').exists())
