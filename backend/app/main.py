from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.core.config import settings
from app.api import auth, workout, nutrition, stats, profile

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

@app.get("/")
def read_root():
    return {
        "message": "Bienvenido a la API del MVP FitTrack. Visita /docs para ver la documentación interactiva."
    }
