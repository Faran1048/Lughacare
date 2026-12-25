@echo off
cd /d "%~dp0"
if not exist .phone\Scripts\python.exe py -3.11 -m venv .phone
if errorlevel 1 exit /b 1
.phone\Scripts\python.exe -m pip install -r requirements.txt faster-whisper aiohttp
if errorlevel 1 exit /b 1
.phone\Scripts\python.exe test_phone.py
if errorlevel 1 exit /b 1
.phone\Scripts\python.exe phone.py
pause
