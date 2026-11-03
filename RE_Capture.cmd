@echo off
setlocal
rem Developer polling fallback. Run before launch; initialization can be missed.
rem All players must use the same --match value and distinct --client values.
if "%~5"=="" (
  echo Usage: RE_Capture.cmd ^<game-root^> ^<match-id^> ^<client-id^> ^<participants^> ^<output-dir^> [--damage]
  exit /b 2
)
set "damage_arg="
if /I "%~6"=="--damage" set "damage_arg=--damage"
if not "%~6"=="" if not defined damage_arg exit /b 2
call conda run -n waw2 python "%~dp0tools\re_capture_worker.py" --root "%~1" --match "%~2" --client "%~3" --participants "%~4" --output "%~5" %damage_arg%
exit /b %ERRORLEVEL%
