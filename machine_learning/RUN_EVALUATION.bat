@echo off
setlocal
cd /d "%~dp0"
".venv\Scripts\python.exe" Machine_Learning\Evaluation\evaluate.py
".venv\Scripts\python.exe" Machine_Learning\Explainable_AI\explain.py
pause
