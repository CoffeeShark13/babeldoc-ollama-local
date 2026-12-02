@echo off
title BabelDOC Local - close this window to stop
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo Run setup.ps1 first.
  pause
  exit /b 1
)
".venv\Scripts\python.exe" "%~dp0launcher.py"
if errorlevel 1 pause
