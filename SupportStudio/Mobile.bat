@echo off
setlocal
cd /d "%~dp0"
echo LughaCare - internet calls
echo Opens a temporary Cloudflare tunnel for the mobile app only.
echo Keep the QR private. Close this window to end the session.
where cloudflared >nul 2>&1
if errorlevel 1 (
 echo Install cloudflared and reopen this launcher.
 pause
 exit /b 1
)
if exist .mobile\quick.bat (
 call .mobile\quick.bat
 exit /b
)
if not exist .mobile\Scripts\python.exe py -3.11 -m venv .mobile
if not exist .mobile\Scripts\python.exe goto fail
.mobile\Scripts\python.exe -c "import qrcode, PIL, faster_whisper, app" 2>nul
if errorlevel 1 (
 .mobile\Scripts\python.exe -m pip install -r requirements-mobile.txt
 if errorlevel 1 goto fail
)
.mobile\Scripts\python.exe -u mobile.py --phones
:fail
pause

