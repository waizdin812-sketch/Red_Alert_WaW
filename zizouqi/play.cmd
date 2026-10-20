@echo off
setlocal
"%~dp0build\dist\WAWAutoChess\WAWAutoChess.exe" play --game-dir "%~dp0.."
endlocal
