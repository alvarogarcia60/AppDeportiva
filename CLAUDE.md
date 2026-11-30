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
cp .env.example .env                                # y pon una SECRET_KEY propia
alembic upgrade head                                # crea/actualiza fittrack.db (no se sube al repo)
uvicorn app.main:app --reload                       # al arrancar carga el catálogo común

# Frontend (http://localhost:5173)
cd frontend
cp .env.example .env                                # VITE_API_URL
npm ci
npm run dev
```
Comprobaciones: `npm run build` (incluye `tsc`) y `npm run lint` en frontend; `python -m pytest` en backend.

## Estructura
- `backend/app/api/`: routers (`auth`, `workout`, `nutrition`, `stats`, `profile`), prefijo `/api/v1`.
- `backend/app/models/models.py`: todos los modelos SQLAlchemy. Cualquier cambio de modelo necesita una migración Alembic (`alembic revision --autogenerate -m "..."`).
- `backend/app/services/`: lógica de negocio (`nutrition_calculator`, `diet_generator`, `routine_generator`).
- `backend/app/services/catalog.py`: **único** catálogo común de alimentos (en crudo) y ejercicios; `seed_catalog` es idempotente. Alimentos y ejercicios con `owner_id` son privados de ese usuario; usa `visible_foods` / `visible_exercises` para consultarlos.
- `backend/tests/`: tests con pytest (BD temporal).
- `frontend/src/pages/`: una página por pestaña (Dashboard, Gym, Nutrition, Profile, Auth). `frontend/src/services/api.ts` es el cliente HTTP.

## Convenciones
- Pesos de alimentos siempre **en crudo** y en gramos; macros por 100 g.
- Pesos en kg; series como `peso × reps`, con soporte de dropsets.
- SQLite con `PRAGMA foreign_keys=ON` (ver `core/database.py`). Las migraciones usan `render_as_batch`.
- Nunca borrar datos que el usuario ha apuntado a mano (diario, rutinas propias) desde un generador.
- El repositorio es **público**: no subir datos personales, `.env` ni bases de datos con datos reales.
- Plan de trabajo priorizado en `docs/PLAN_MEJORAS.md`.
