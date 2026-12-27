@echo off
setlocal
cd /d "%~dp0" || exit /b 1
if not exist ".venv\Scripts\python.exe" (
  echo Create the local Python environment first. See README.md.
  pause
  exit /b 1
)
echo Retail Decision Lab - Press Ctrl+C to stop.
if /i "%~1"=="--no-browser" (
  ".venv\Scripts\python.exe" studio.py serve --port 0 --no-browser
) else (
  ".venv\Scripts\python.exe" studio.py serve --port 0
)
if errorlevel 1 (
  echo Unable to open the lab. Check dependencies with lab.py doctor.
  pause
  exit /b 1
)
