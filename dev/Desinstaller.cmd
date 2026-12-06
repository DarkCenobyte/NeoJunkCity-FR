@echo off
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0patch.ps1" -Action Desinstaller
set result=%errorlevel%
pause
exit /b %result%
