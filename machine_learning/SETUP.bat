@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo Creating virtual environment with system Python...
  python -m venv .venv
)
".venv\Scripts\python.exe" -m pip install --upgrade pip
".venv\Scripts\python.exe" -m pip install -r requirements-development.txt
if not exist ".env" copy ".env.example" ".env" >nul
echo Setup finished. Edit .env to set AGRIPREDICT_ADMIN_TOKEN before using admin API operations.
pause
