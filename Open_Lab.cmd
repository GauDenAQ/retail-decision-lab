@echo off
setlocal DisableDelayedExpansion
cd /d "%~dp0" || exit /b 1
set "LAB_PYTHON=.venv\Scripts\python.exe"
if exist ".local\win313\ready.txt" (
  if not exist ".local\win313\python.exe" goto damaged
  ".local\win313\python.exe" -B -X utf8 tools\windows\prepare.py --check-installed >nul
  if errorlevel 1 goto damaged
  set "LAB_PYTHON=.local\win313\python.exe"
)
if not exist "%LAB_PYTHON%" (
  echo Run Setup_Lab.cmd once or prepare a local .venv. See README.md.
  if /i not "%~1"=="--no-browser" pause
  exit /b 1
)
echo Retail Decision Lab - Press Ctrl+C to stop.
if /i "%~1"=="--no-browser" (
  "%LAB_PYTHON%" -B -X utf8 studio.py serve --port 0 --start home --no-browser
) else (
  "%LAB_PYTHON%" -B -X utf8 studio.py serve --port 0 --start home
)
if errorlevel 1 (
  echo Unable to open the lab. Check dependencies with lab.py doctor.
  if /i not "%~1"=="--no-browser" pause
  exit /b 1
)
exit /b 0

:damaged
echo Local installation check failed. No files were replaced.
echo Run Setup_Lab.cmd --quiet for recovery instructions. See tools\windows\README.md.
if /i not "%~1"=="--no-browser" pause
exit /b 1
