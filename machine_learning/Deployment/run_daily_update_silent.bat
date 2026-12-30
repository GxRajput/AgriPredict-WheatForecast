@echo off
REM Silent daily wrapper for Windows Task Scheduler.
REM Runs the AgriPredict daily update and writes a timestamped log.
setlocal
cd /d "%~dp0.."
if not exist "Logs" mkdir "Logs"
set STAMP=%DATE:/=-%_%TIME::=-%
set STAMP=%STAMP: =_%
".venv\Scripts\python.exe" "Machine_Learning\Automation\daily_update.py" >> "Logs\daily_update_scheduled.log" 2>&1
exit /b %ERRORLEVEL%
