@echo off
setlocal

cd /d "%~dp0"

echo Building StartGame_1.36v4 in onedir mode...
call conda run -n waw2 pyinstaller --noconfirm --clean WAWlauncher.spec
if errorlevel 1 (
    echo Build failed.
    exit /b 1
)

echo Build completed:
echo %~dp0dist\StartGame_1.36v4\StartGame_1.36v4.exe
exit /b 0
