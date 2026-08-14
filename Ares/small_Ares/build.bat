@echo off
setlocal EnableExtensions EnableDelayedExpansion
set "ROOT=%~dp0"
set "VSROOT=D:\Programs\VisualStudio\VS2022"
set "LOG=%ROOT%build.log"
set "EXITFILE=%ROOT%build.exit"

del /q "%EXITFILE%" 2>nul
>"%LOG%" echo small_Ares build started %date% %time%
if not exist "%VSROOT%\MSBuild\Current\Bin\MSBuild.exe" (
  >>"%LOG%" echo MSBuild was not found at "%VSROOT%\MSBuild\Current\Bin\MSBuild.exe".
  >"%EXITFILE%" echo 2
  exit /b 2
)

cd /d "%ROOT%"
"%VSROOT%\MSBuild\Current\Bin\MSBuild.exe" "%ROOT%small_Ares.sln" /m:1 /t:Build /property:Configuration=Release /property:Platform=Win32 /consoleloggerparameters:NoSummary >>"%LOG%" 2>&1
set "CODE=!errorlevel!"
>>"%LOG%" echo small_Ares build finished with exit code !CODE!.
>"%EXITFILE%" echo !CODE!
exit /b !CODE!