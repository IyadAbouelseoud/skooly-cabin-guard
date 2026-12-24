@echo off
rem Double-click me to rehearse CabinGuard on this laptop. The first start takes a few minutes.
cd /d "%~dp0.."
where py >nul 2>nul
if errorlevel 1 (
  echo Python is not installed. Get it from https://www.python.org/downloads/ and run me again.
  pause
  exit /b 1
)
if not exist .venv\Scripts\python.exe py -3 -m venv .venv
if errorlevel 1 goto failed
.venv\Scripts\python.exe -m pip install --quiet --disable-pip-version-check -r rehearsal\requirements.txt
if errorlevel 1 goto failed
.venv\Scripts\python.exe rehearsal\run.py
pause
exit /b 0
:failed
echo Something went wrong. Copy the text above and send it to Claude.
pause
exit /b 1
