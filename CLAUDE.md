# AppDeportiva (FitTrack)

App de entrenamiento y nutrición deportiva: registro de entrenos, pesos corporales, dietas y generación de dietas variadas (en el futuro, con IA). Interfaz y textos en español.

## Stack
- **backend/**: Python 3.12+, FastAPI, SQLAlchemy 2, Alembic, SQLite (`fittrack.db`), JWT (python-jose + passlib/bcrypt).
- **frontend/**: React 19 + TypeScript + Vite, `lucide-react` para iconos, CSS propio (`src/styles/variables.css`, `app.css`). Sin librería de estado ni de componentes.

## Arrancar en local
```bash
# Backend (http://127.0.0.1:8000, docs en /docs)
cd backend
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
alembic upgrade head
python seed.py && python seed_workouts.py           # alimentos y ejercicios base
uvicorn app.main:app --reload

# Frontend (http://localhost:5173)
cd frontend
npm install
npm run dev
```
Comprobaciones: `npm run build` (incluye `tsc`) y `npm run lint` en frontend; `pytest` en backend (aún no hay tests).

## Estructura
- `backend/app/api/`: routers (`auth`, `workout`, `nutrition`, `stats`, `profile`), prefijo `/api/v1`.
- `backend/app/models/models.py`: todos los modelos SQLAlchemy. Cualquier cambio de modelo necesita una migración Alembic (`alembic revision --autogenerate -m "..."`).
- `backend/app/services/`: lógica de negocio (`nutrition_calculator`, `diet_generator`, `routine_generator`).
- `frontend/src/pages/`: una página por pestaña (Dashboard, Gym, Nutrition, Profile, Auth). `frontend/src/services/api.ts` es el cliente HTTP.

## Convenciones
- Pesos de alimentos siempre **en crudo** y en gramos; macros por 100 g.
- Pesos en kg; series como `peso × reps`, con soporte de dropsets.
- El repositorio es **público**: no subir datos personales, `.env` ni bases de datos con datos reales.
- Plan de trabajo priorizado en `docs/PLAN_MEJORAS.md`.
