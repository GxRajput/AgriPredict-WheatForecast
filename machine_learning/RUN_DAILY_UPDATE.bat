@echo off
setlocal
cd /d "%~dp0"
".venv\Scripts\python.exe" Machine_Learning\Automation\daily_update.py
pause
