$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
Set-Location $Root

Write-Host "1/5 - Verifica spazio e cartelle..."
$drive = [System.IO.Path]::GetPathRoot($Root)
$disk = Get-CimInstance Win32_LogicalDisk -Filter "DeviceID='$($drive.TrimEnd('\'))'"
if ($disk) {
  $freeGB = [math]::Round($disk.FreeSpace / 1GB, 2)
  Write-Host "Spazio libero sulla unita $drive : $freeGB GB"
  if ($freeGB -lt 2) { throw "Meno di 2 GB liberi. Libera spazio prima di procedere." }
}
@("project","environment","models","data","backups","configs") | ForEach-Object {
  New-Item -ItemType Directory -Force -Path (Join-Path $Root $_) | Out-Null
}

Write-Host "2/5 - Ricerca Python..."
$python = $null
if (Get-Command py -ErrorAction SilentlyContinue) {
  try { & py -3.11 --version *> $null; if ($LASTEXITCODE -eq 0) { $python = "py -3.11" } } catch {}
  if (-not $python) {
    try { & py -3.12 --version *> $null; if ($LASTEXITCODE -eq 0) { $python = "py -3.12" } } catch {}
  }
}
if (-not $python -and (Get-Command python -ErrorAction SilentlyContinue)) {
  & python --version
  if ($LASTEXITCODE -eq 0) { $python = "python" }
}
if (-not $python) {
  throw "Python 3.11/3.12 non trovato. Installa Python per Windows e rilancia il setup."
}

Write-Host "3/5 - Creazione ambiente Python sulla USB..."
$venv = Join-Path $Root "environment\venv"
if (-not (Test-Path (Join-Path $venv "Scripts\python.exe"))) {
  if ($python -eq "py -3.11") { & py -3.11 -m venv $venv }
  elseif ($python -eq "py -3.12") { & py -3.12 -m venv $venv }
  else { & python -m venv $venv }
  if ($LASTEXITCODE -ne 0) { throw "Creazione ambiente virtuale non riuscita." }
}

Write-Host "4/5 - Installazione dipendenze..."
$venvPython = Join-Path $venv "Scripts\python.exe"
& $venvPython -m pip install --upgrade pip
if ($LASTEXITCODE -ne 0) { throw "Aggiornamento pip non riuscito." }
& $venvPython -m pip install -r (Join-Path $Root "requirements.txt")
if ($LASTEXITCODE -ne 0) { throw "Installazione dipendenze non riuscita." }

Write-Host "5/5 - Verifica..."
& $venvPython -m simulator.cli list-scenarios
if ($LASTEXITCODE -ne 0) { throw "Verifica del simulatore non riuscita." }
Write-Host ""
Write-Host "Configurazione completata sulla chiavetta."
Write-Host "Esegui AVVIA-STUB.bat per il primo test."
