@echo off
setlocal

cd /d "%~dp0"

echo Building native CPU benchmark...
call conda run -n waw2 python tools/build_cpu_benchmark.py
if errorlevel 1 exit /b 1

echo Building StartGame in onedir mode...
call conda run -n waw2 pyinstaller --noconfirm --clean WAWlauncher.spec
if errorlevel 1 (
    echo Build failed.
    exit /b 1
)

echo Build completed:
echo %~dp0dist\StartGame\StartGame.exe
exit /b 0
