@echo off
setlocal
cd /d "%~dp0"
echo ==========================================
echo   MCP Simulator - setup su chiavetta USB
echo ==========================================
where py >nul 2>nul
if errorlevel 1 (
  echo ERRORE: launcher Python "py" non trovato.
  echo Installa Python 3.11 o 3.12 e seleziona "Add Python to PATH".
  pause
  exit /b 1
)
if not exist "project\requirements.txt" (
  echo ERRORE: cartella project non valida.
  pause
  exit /b 1
)
if not exist "project\.venv\Scripts\python.exe" (
  echo Creo ambiente virtuale sulla chiavetta...
  py -3.11 -m venv "project\.venv"
  if errorlevel 1 (
    echo Python 3.11 non disponibile. Provo con Python 3.12...
    py -3.12 -m venv "project\.venv"
  )
)
if not exist "project\.venv\Scripts\python.exe" (
  echo ERRORE: impossibile creare l'ambiente virtuale.
  pause
  exit /b 1
)
echo Aggiorno pip...
"project\.venv\Scripts\python.exe" -m pip install --upgrade pip
echo Installo dipendenze...
"project\.venv\Scripts\python.exe" -m pip install -r "project\requirements.txt"
if errorlevel 1 (
  echo ERRORE durante l'installazione. Controlla connessione e spazio libero.
  pause
  exit /b 1
)
if not exist "project\data" mkdir "project\data"
echo.
echo Setup completato sulla chiavetta.
echo Avvia run_simulator.bat per eseguire il simulatore.
pause
