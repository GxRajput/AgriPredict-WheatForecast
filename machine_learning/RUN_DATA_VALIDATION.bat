@echo off
setlocal
cd /d "%~dp0"
".venv\Scripts\python.exe" Machine_Learning\Preprocessing\preprocess.py
".venv\Scripts\python.exe" Machine_Learning\Preprocessing\validate_dataset.py
pause
