@echo off
setlocal
cd /d "%~dp0"
if not exist "project\.venv\Scripts\python.exe" (
  echo Esegui prima setup_usb.bat.
  pause
  exit /b 1
)
echo Assicurati che Ollama sia installato e attivo sul PC.
"project\.venv\Scripts\python.exe" -m simulator.cli run --model ollama --model-name qwen2.5:7b --scenario all --runs 3
pause
