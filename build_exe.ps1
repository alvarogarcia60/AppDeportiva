# build_exe.ps1 - Genera FitTrack.exe con PyInstaller (modo unificado: backend + frontend dist)
param(
  [switch]$NoBuildFrontend
)

Set-StrictMode -Version Latest

$root = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $root

# Si FitTrack.exe sigue abierto, lo cerramos para evitar [WinError 5] Acceso denegado
$running = Get-Process -Name "FitTrack" -ErrorAction SilentlyContinue
if ($running) {
  Write-Host "Cerrando proceso previo de FitTrack.exe..." -ForegroundColor Yellow
  $running | Stop-Process -Force
  Start-Sleep -Milliseconds 800
}

Write-Host "Compilando FitTrack.exe..." -ForegroundColor Cyan

if (-not $NoBuildFrontend) {
  $npm = Get-Command npm -ErrorAction SilentlyContinue
  if (-not $npm) {
    Write-Host "npm no encontrado. Instala Node.js primero o usa -NoBuildFrontend." -ForegroundColor Red
    exit 1
  }
  if (-not (Test-Path "frontend\dist\index.html")) {
    Write-Host "Compilando frontend..." -ForegroundColor Yellow
    Push-Location "frontend"
    npm install
    if ($LASTEXITCODE -ne 0) { Pop-Location; exit 1 }
    npm run build
    if ($LASTEXITCODE -ne 0) { Pop-Location; exit 1 }
    Pop-Location
  }
}

$venv = "backend\.venv"
$py = Join-Path $venv "Scripts\python.exe"
if (-not (Test-Path $py)) {
  Write-Host "Creando venv..." -ForegroundColor Yellow
  python -m venv $venv
}

& $py -m pip install --upgrade pip
& $py -m pip install -r "backend\requirements.txt"
& $py -m pip install pyinstaller

Write-Host "Ejecutando PyInstaller..." -ForegroundColor Yellow

$addData = "frontend\dist;frontend\dist"
& $py -m PyInstaller --noconfirm --onefile --name FitTrack `
  --add-data $addData `
  --paths backend `
  --collect-all fastapi --collect-all uvicorn --collect-all sqlalchemy `
  --collect-all starlette --collect-all pydantic --collect-all pydantic_settings `
  --collect-all passlib --collect-all python_jose --collect-all bcrypt `
  --collect-all alembic --collect-all httpx `
  run.py

if ($LASTEXITCODE -eq 0) {
  $exe = Join-Path $root "dist\FitTrack.exe"
  if (Test-Path "backend\fittrack.db") {
    Copy-Item "backend\fittrack.db" -Destination (Join-Path $root "dist\fittrack.db") -Force
    Write-Host "Base de datos fittrack.db copiada a la carpeta dist." -ForegroundColor Yellow
  }
  Write-Host "OK. EXE generado: $exe" -ForegroundColor Green
} else {
  Write-Host "Fallo al generar exe" -ForegroundColor Red
  exit 1
}
