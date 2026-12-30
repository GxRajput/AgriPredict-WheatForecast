@echo off
setlocal
cd /d "%~dp0"
".venv\Scripts\python.exe" Machine_Learning\Inference\predict.py --horizon 7
".venv\Scripts\python.exe" Machine_Learning\Inference\predict.py --horizon 30
pause
