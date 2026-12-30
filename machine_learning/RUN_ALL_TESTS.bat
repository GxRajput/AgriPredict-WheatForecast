@echo off
setlocal
cd /d "%~dp0"
".venv\Scripts\python.exe" Scripts\run_all_tests.py
pause
