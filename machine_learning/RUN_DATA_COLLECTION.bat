@echo off
setlocal
cd /d "%~dp0"
".venv\Scripts\python.exe" Machine_Learning\Data_Collection\Web_Collectors\amis_collector.py --market-id 16 --start 2007-05-09 --end today --workers 1 --reverse
pause
