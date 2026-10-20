@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0"

where python >nul 2>nul
if errorlevel 1 (
  echo Python no encontrado.
  echo Instala Python 3.11+ desde https://www.python.org/downloads/
  pause
  exit /b 1
)

python "%~dp0run.py"
pause
endlocal
