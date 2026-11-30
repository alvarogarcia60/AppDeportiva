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
- `backend/app/services/`: lógica de negocio (`nutrition_calculator`, `diet_generator`, `routine_generator`, `progression`, `marks_import`).
- `backend/app/services/progression.py`: doble progresión. `suggest()` es lógica pura (sin BD); `GET /workouts/routines/{id}/next` devuelve "la vez pasada" y lo que toca hoy por ejercicio.
- `backend/app/services/marks_import.py` + `backend/import_marcas.py`: importan hojas de marcas en Markdown (`peso×reps`, `/lado`, `+ peso×reps` = dropset). También `POST /workouts/import-marks` y el botón "Importar marcas". Las hojas tienen datos personales: nunca al repo.
- `backend/app/services/catalog.py`: **único** catálogo común de alimentos (en crudo) y ejercicios; `seed_catalog` es idempotente. Alimentos y ejercicios con `owner_id` son privados de ese usuario; usa `visible_foods` / `visible_exercises` para consultarlos.
- `backend/tests/`: tests con pytest (BD temporal).
- `frontend/src/pages/`: una página por pestaña (Dashboard, Gym, Nutrition, Profile, Auth). `frontend/src/services/api.ts` es el cliente HTTP.
- `frontend/src/components/workout/`: entreno en curso (`ActiveWorkout`) y su borrador en `localStorage` (`workoutDraft.ts`). Tipos en `src/types/workout.ts`, formato de series en `src/utils/sets.ts`.

## Convenciones
- Pesos de alimentos siempre **en crudo** y en gramos; macros por 100 g.
- Pesos en kg; series como `peso × reps`. Cada serie tiene `set_number` y `drop_index` (0 = serie principal, 1+ = bajadas del dropset), `per_side` (peso por lado), reps decimales de media en media (`None` = no anotadas).
- Rutinas con rango de reps (`target_reps_min`/`target_reps_max`) e incremento de peso opcional. Subir peso solo cuando todas las series objetivo llegan al techo; si no, mismo peso e igualar o superar reps.
- Sesiones con fecha desconocida: `date_is_estimated = True` (la fecha solo sirve para ordenar).
- Todo es por usuario (`user_id`/`owner_id`): la app se usará con más usuarios más adelante.
- SQLite con `PRAGMA foreign_keys=ON` (ver `core/database.py`). Las migraciones usan `render_as_batch`.
- Nunca borrar datos que el usuario ha apuntado a mano (diario, rutinas propias) desde un generador.
- El repositorio es **público**: no subir datos personales, `.env` ni bases de datos con datos reales.
- Plan de trabajo priorizado en `docs/PLAN_MEJORAS.md`.
