@echo off
title BabelDOC Local - close this window to stop
cd /d "%~dp0"
setlocal
set "BABELDOC_PYTHON=.venv\Scripts\python.exe"
if exist "installed.mode" set "BABELDOC_PYTHON=python\python.exe"
if not exist "%BABELDOC_PYTHON%" (
  echo Run setup.ps1 first.
  pause
  exit /b 1
)
"%BABELDOC_PYTHON%" -B -X utf8 "%~dp0launcher.py" %*
if errorlevel 1 pause
