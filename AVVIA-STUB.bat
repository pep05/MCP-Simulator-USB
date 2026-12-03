@echo off
cd /d "%~dp0"
if not exist "environment\venv\Scripts\python.exe" (
  echo Ambiente non configurato. Esegui prima SETUP-USB.bat
  pause
  exit /b 1
)
"environment\venv\Scripts\python.exe" -m simulator.cli run --model stub --scenario all --runs 1
"environment\venv\Scripts\python.exe" -m simulator.cli report
pause
