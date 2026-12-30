@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo Virtual environment not found. Run SETUP.bat first.
  pause
  exit /b 1
)
set AGRIPREDICT_AUTO_UPDATE=1
start "" cmd /c "timeout /t 3 /nobreak >nul & start "" http://127.0.0.1:8000/"
".venv\Scripts\python.exe" Prediction_Service\start_api.py
pause
