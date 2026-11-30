from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.core.config import settings
from app.core.database import SessionLocal
from app.api import auth, workout, nutrition, stats, profile
from app.services.catalog import seed_catalog


@asynccontextmanager
async def lifespan(_app: FastAPI):
    # Catálogo común de alimentos y ejercicios (idempotente)
    with SessionLocal() as db:
        seed_catalog(db)
    yield


app = FastAPI(
    title=settings.PROJECT_NAME,
    openapi_url=f"{settings.API_V1_STR}/openapi.json",
    lifespan=lifespan,
)


app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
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
