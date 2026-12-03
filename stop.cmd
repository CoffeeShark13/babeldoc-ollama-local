@echo off
cd /d "%~dp0"
setlocal
set "BABELDOC_PYTHON=.venv\Scripts\python.exe"
if exist "installed.mode" set "BABELDOC_PYTHON=python\python.exe"
if not exist "%BABELDOC_PYTHON%" (
  echo Close the BabelDOC Local startup window to stop the service.
  pause
  exit /b 1
)
"%BABELDOC_PYTHON%" -B -X utf8 "%~dp0launcher.py" --stop
if errorlevel 1 pause
