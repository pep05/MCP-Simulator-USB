@echo off
setlocal
cd /d "%~dp0"
echo ===========================================
echo   CONFIGURAZIONE MCP SIMULATOR SU USB
echo ===========================================
echo Percorso: %~dp0
echo.
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0scripts\setup-usb.ps1"
if errorlevel 1 (
  echo.
  echo Setup terminato con errori. Leggi il messaggio sopra.
  pause
  exit /b 1
)
echo.
echo Setup completato.
pause
