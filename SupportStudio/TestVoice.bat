@echo off
cd /d "%~dp0"
if exist expanded\ctc.pt (
  py -3.11 VoiceTest.py --expanded
) else (
  py -3.11 VoiceTest.py
)
if errorlevel 1 pause
