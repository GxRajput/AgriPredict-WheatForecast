@echo off
setlocal
cd /d "%~dp0"
".venv\Scripts\python.exe" Machine_Learning\Preprocessing\preprocess.py
".venv\Scripts\python.exe" Machine_Learning\Feature_Engineering\build_features.py
".venv\Scripts\python.exe" Machine_Learning\Training\train.py
pause
