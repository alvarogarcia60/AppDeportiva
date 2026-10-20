@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0"

echo ===================================================
echo     FitTrack - Modo Desarrollo (Hot Reload)
echo ===================================================

where python >nul 2>nul
if errorlevel 1 (
  echo Python no encontrado en el sistema.
  pause
  exit /b 1
)

where npm >nul 2>nul
if errorlevel 1 (
  echo Node.js/npm no encontrado en el sistema.
  pause
  exit /b 1
)

echo Iniciando Backend (FastAPI en http://127.0.0.1:8000)...
start "FitTrack - Backend" cmd /k "cd /d ""%~dp0backend"" && if exist .venv\Scripts\activate.bat (call .venv\Scripts\activate.bat) && uvicorn app.main:app --reload --port 8000"

echo Iniciando Frontend (Vite en http://localhost:5173)...
start "FitTrack - Frontend" cmd /k "cd /d ""%~dp0frontend"" && npm run dev"

echo.
echo Listo. Se han abierto ambas ventanas para desarrollo en tiempo real.
timeout /t 3 >nul
endlocal

