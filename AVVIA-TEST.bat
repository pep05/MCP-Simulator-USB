@echo off
cd /d "%~dp0"
"environment\venv\Scripts\python.exe" -m pytest -q
pause
