# FitTrack (App Deportiva)

Aplicación MVP para seguimiento de entreno, nutrición y objetivos.

## Arranque rápido (1 solo comando)

Doble clic en `Iniciar FitTrack.bat`.

El lanzador crea el entorno virtual, instala dependencias, compila el frontend y arranca todo en http://127.0.0.1:8000 (el backend sirve el frontend compilado).

Requisitos: Python 3.11+ y Node.js 22+.

## Arranque manual

### Unificado (producción local)
```powershell
python run.py
```

### Desarrollo (dos terminales)
```powershell
# Terminal 1
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```
```powershell
# Terminal 2
cd frontend
npm install
npm run dev  # http://localhost:5173
```

## Generar .EXE

```powershell
.\build_exe.ps1
```
Genera `dist\FitTrack.exe`. Si ya tienes `frontend/dist/`, puedes usar `-NoBuildFrontend`.