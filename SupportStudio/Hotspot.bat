@echo off
setlocal
cd /d "%~dp0"
if exist .hotspot-local.cmd (
 call .hotspot-local.cmd
 pause
 exit /b
)
if not exist .hotspot\Scripts\python.exe py -3.11 -m venv .hotspot
if not exist .hotspot\Scripts\python.exe goto fail
.hotspot\Scripts\python.exe -c "import mobile,guide,cryptography,faster_whisper" 2>nul
if errorlevel 1 (
 .hotspot\Scripts\python.exe -m pip install --timeout 180 --retries 8 -r requirements-mobile.txt cryptography
 if errorlevel 1 goto fail
)
.hotspot\Scripts\python.exe -u hotspot.py
:fail
pause
