import sys
from pathlib import Path
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from sqlalchemy import text

from app.core.config import settings
from app.core.database import engine, Base
import app.models  # Asegura el registro de todos los modelos SQLAlchemy
from app.api import auth, workout, nutrition, stats, profile

# Crear tablas en la base de datos si aún no existen
Base.metadata.create_all(bind=engine)

def ensure_schema_migrations():
    try:
        with engine.connect() as conn:
            cur_food = [r[1] for r in conn.execute(text("PRAGMA table_info(foods)")).fetchall()]
            if "allergens" not in cur_food:
                conn.execute(text("ALTER TABLE foods ADD COLUMN allergens TEXT DEFAULT ''"))
            if "meal_type" not in cur_food:
                conn.execute(text("ALTER TABLE foods ADD COLUMN meal_type TEXT DEFAULT 'almuerzo,cena'"))

            cur_prof = [r[1] for r in conn.execute(text("PRAGMA table_info(user_profiles)")).fetchall()]
            if "allergens" not in cur_prof:
                conn.execute(text("ALTER TABLE user_profiles ADD COLUMN allergens TEXT DEFAULT ''"))
            if "disliked_foods" not in cur_prof:
                conn.execute(text("ALTER TABLE user_profiles ADD COLUMN disliked_foods TEXT DEFAULT ''"))
            if "favorite_foods" not in cur_prof:
                conn.execute(text("ALTER TABLE user_profiles ADD COLUMN favorite_foods TEXT DEFAULT ''"))
            if "meals_count" not in cur_prof:
                conn.execute(text("ALTER TABLE user_profiles ADD COLUMN meals_count INTEGER DEFAULT 3"))
            if "meals_distribution" not in cur_prof:
                conn.execute(text("ALTER TABLE user_profiles ADD COLUMN meals_distribution TEXT DEFAULT ''"))
            conn.commit()
    except Exception as e:
        print("Schema migration note:", e)

ensure_schema_migrations()

app = FastAPI(
    title=settings.PROJECT_NAME,
    openapi_url=f"{settings.API_V1_STR}/openapi.json"
)

# Configuración de CORS para permitir peticiones desde el frontend (Vite React usa por defecto http://localhost:5173)
origins = [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
    "http://localhost:5174",
    "http://127.0.0.1:5174",
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Registrar enrutadores de la API
app.include_router(auth.router, prefix=settings.API_V1_STR)
app.include_router(workout.router, prefix=settings.API_V1_STR)
app.include_router(nutrition.router, prefix=settings.API_V1_STR)
app.include_router(stats.router, prefix=settings.API_V1_STR)
app.include_router(profile.router, prefix=f"{settings.API_V1_STR}/profile", tags=["Profile"])

# Localizar el frontend compilado tanto en desarrollo como empaquetado en .exe
def get_frontend_dist() -> Path | None:
    candidates = []

    # 1. Modo empaquetado PyInstaller (sys._MEIPASS)
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        candidates.append(Path(sys._MEIPASS) / "frontend" / "dist")
        candidates.append(Path(sys._MEIPASS) / "dist")

    # 2. Directorio del ejecutable .exe
    if getattr(sys, "frozen", False):
        exe_dir = Path(sys.executable).resolve().parent
        candidates.append(exe_dir / "frontend" / "dist")
        candidates.append(exe_dir / "dist")

    # 3. Entorno de desarrollo local
    current_file = Path(__file__).resolve()
    candidates.append(current_file.parents[2] / "frontend" / "dist")
    candidates.append(current_file.parents[1] / "frontend" / "dist")
    candidates.append(current_file.parents[2] / "frontend_dist")

    for candidate in candidates:
        if candidate.is_dir() and (candidate / "index.html").exists():
            return candidate

    for candidate in candidates:
        if candidate.is_dir():
            return candidate

    return None

dist_to_serve = get_frontend_dist()

if dist_to_serve is not None:
    # Montamos el frontend en "/" (las rutas API ya están registradas y tienen prioridad)
    app.mount("/", StaticFiles(directory=str(dist_to_serve), html=True), name="frontend")
else:
    @app.get("/")
    def read_root():
        return {
            "message": "Bienvenido a la API del MVP FitTrack. Visita /docs para ver la documentación interactiva."
        }
