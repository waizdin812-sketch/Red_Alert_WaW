@echo off
setlocal
set "BUILD_EXIT_CODE=1"
cd /d "%~dp0.."
if errorlevel 1 goto :finish

rem Explorer does not necessarily inherit an activated Conda environment.
set "CONDA_CMD="
if defined CONDA_EXE if exist "%CONDA_EXE%" set "CONDA_CMD=%CONDA_EXE%"
if not defined CONDA_CMD (
  for /f "delims=" %%I in ('where conda 2^>nul') do if not defined CONDA_CMD set "CONDA_CMD=%%I"
)
if not defined CONDA_CMD (
  for %%I in (
    "%USERPROFILE%\anaconda3\Scripts\conda.exe"
    "%USERPROFILE%\miniconda3\Scripts\conda.exe"
    "%LOCALAPPDATA%\anaconda3\Scripts\conda.exe"
    "%LOCALAPPDATA%\miniconda3\Scripts\conda.exe"
    "%ProgramData%\anaconda3\Scripts\conda.exe"
    "%ProgramData%\miniconda3\Scripts\conda.exe"
  ) do if not defined CONDA_CMD if exist "%%~I" set "CONDA_CMD=%%~I"
)
if not defined CONDA_CMD (
  echo [ERROR] Conda was not found. Run this script from Anaconda Prompt,
  echo or set CONDA_EXE to the full path of your conda.exe.
  goto :finish
)

echo Using Conda: "%CONDA_CMD%"
echo Checking PyInstaller in environment waw2...
call "%CONDA_CMD%" run --no-capture-output -n waw2 python -m PyInstaller --version
if errorlevel 1 (
  echo [ERROR] Could not run PyInstaller in environment waw2.
  echo Check that waw2 exists and install PyInstaller with:
  echo   conda run -n waw2 python -m pip install pyinstaller
  goto :finish
)
call "%CONDA_CMD%" run --no-capture-output -n waw2 python -m PyInstaller --noconfirm --clean --onedir --windowed ^
  --name WAW-Multiplayer-Diagnostic ^
  --paths "." ^
  --hidden-import launcher_lib.core.mp_spawn_config ^
  --hidden-import launcher_lib.utils.mix.crypto ^
  --add-data "tools;tools" ^
  tools\multiplayer_diagnostic_gui.py
set "BUILD_EXIT_CODE=%errorlevel%"
if not "%BUILD_EXIT_CODE%"=="0" (
  echo [ERROR] Build failed. See the output above.
  goto :finish
)
echo Built "%CD%\dist\WAW-Multiplayer-Diagnostic\WAW-Multiplayer-Diagnostic.exe"

:finish
echo.
rem Use --no-pause when calling from automation or an existing terminal.
if /i not "%~1"=="--no-pause" pause
exit /b %BUILD_EXIT_CODE%
