@echo off
for /f "usebackq tokens=*" %%i in (`"%ProgramFiles(x86)%\Microsoft Visual Studio\Installer\vswhere.exe" -latest -products * -property installationPath`) do set "FUCKRE_VS=%%i"
call "%FUCKRE_VS%\VC\Auxiliary\Build\vcvars32.bat" >nul
if errorlevel 1 exit /b 1
cl /nologo /EHsc /std:c++20 /W3 /D_CRT_SECURE_NO_WARNINGS /Fo"tools\fuck_re\build\\" /Fe"tools\fuck_re\build\test_compression.exe" tools\fuck_re\test_compression.cpp tools\fuck_re\vendor\lz4\lz4.c
if errorlevel 1 exit /b 1
tools\fuck_re\build\test_compression.exe
