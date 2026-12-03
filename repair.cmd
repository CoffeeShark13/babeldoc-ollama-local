@echo off
cd /d "%~dp0"
"python\python.exe" -B -u -X utf8 "%~dp0installer_runtime.py"
if errorlevel 1 pause
