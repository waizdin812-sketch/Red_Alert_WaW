@echo off
setlocal
cd /d "%~dp0"
conda run -n waw2 python -m launcher_lib.ui.re_diagnosis
exit /b %errorlevel%
