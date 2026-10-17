@echo off
setlocal
cd /d "%~dp0.."
where pyinstaller >nul 2>nul
if errorlevel 1 (
  echo PyInstaller is required. Install it with: py -m pip install pyinstaller
  exit /b 1
)
pyinstaller --noconfirm --clean --onedir --windowed ^
  --name WAW-Multiplayer-Diagnostic ^
  --paths "." ^
  --hidden-import launcher_lib.core.mp_spawn_config ^
  --hidden-import launcher_lib.utils.mix.crypto ^
  --add-data "tools;tools" ^
  tools\multiplayer_diagnostic_gui.py
if errorlevel 1 exit /b %errorlevel%
echo Built dist\WAW-Multiplayer-Diagnostic\WAW-Multiplayer-Diagnostic.exe
