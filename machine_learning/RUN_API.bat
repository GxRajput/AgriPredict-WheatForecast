@echo off
setlocal
cd /d "%~dp0"
".venv\Scripts\python.exe" Prediction_Service\start_api.py
pause
