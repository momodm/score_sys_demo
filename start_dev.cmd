@echo off
setlocal
cd /d "%~dp0"
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0scripts\start_dev.ps1" -OpenBrowser
echo.
echo If you want to stop local dev servers, run:
echo powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0scripts\stop_dev.ps1"
echo.
pause
