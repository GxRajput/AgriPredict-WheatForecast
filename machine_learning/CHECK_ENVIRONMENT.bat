@echo off
setlocal
cd /d "%~dp0"
".venv\Scripts\python.exe" Scripts\verify_environment.py
pause
