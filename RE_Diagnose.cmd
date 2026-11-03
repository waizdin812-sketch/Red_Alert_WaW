@echo off
setlocal
cd /d "%~dp0"
conda run -n waw2 python -m tools.re_diagnose %*
exit /b %errorlevel%
