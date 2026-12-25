@echo off
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe py -m venv .venv
call .venv\Scripts\activate.bat
python -m pip install -r requirements.txt
if exist urdu\model.bin python -m pip install faster-whisper
python app.py
pause
