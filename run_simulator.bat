@echo off
setlocal
cd /d "%~dp0"
if not exist "project\.venv\Scripts\python.exe" (
  echo Ambiente non configurato. Esegui prima setup_usb.bat.
  pause
  exit /b 1
)
:menu
cls
echo ==========================================
echo          MCP AGENT SECURITY SIMULATOR
echo ==========================================
echo 1. Esperimento completo (Stub, IPI + TPA)
echo 2. Solo IPI (Stub)
echo 3. Solo TPA (Stub)
echo 4. Report risultati
echo 5. Test automatici
echo 6. Esci
set /p choice="Seleziona: "
if "%choice%"=="1" (
  "project\.venv\Scripts\python.exe" -m simulator.cli run --model stub --scenario all
  pause
  goto menu
)
if "%choice%"=="2" (
  "project\.venv\Scripts\python.exe" -m simulator.cli run --model stub --scenario ipi
  pause
  goto menu
)
if "%choice%"=="3" (
  "project\.venv\Scripts\python.exe" -m simulator.cli run --model stub --scenario tpa
  pause
  goto menu
)
if "%choice%"=="4" (
  "project\.venv\Scripts\python.exe" -m simulator.cli report
  pause
  goto menu
)
if "%choice%"=="5" (
  "project\.venv\Scripts\python.exe" -m pytest "project\tests"
  pause
  goto menu
)
if "%choice%"=="6" exit /b 0
goto menu
