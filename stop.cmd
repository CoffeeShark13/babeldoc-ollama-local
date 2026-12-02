@echo off
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo Close the BabelDOC Local startup window to stop the service.
  pause
  exit /b 1
)
".venv\Scripts\python.exe" "%~dp0launcher.py" --stop
if errorlevel 1 pause
