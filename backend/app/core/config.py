import secrets
import warnings
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    PROJECT_NAME: str = "FitTrack MVP"
    API_V1_STR: str = "/api/v1"

    # JWT & Security. Se lee de la variable de entorno o de backend/.env (ver .env.example).
    SECRET_KEY: str = ""
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24 * 7  # 7 días

    # Database
    DATABASE_URL: str = "sqlite:///./fittrack.db"

    # Orígenes permitidos para CORS, separados por comas
    CORS_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173,http://localhost:5174,http://127.0.0.1:5174"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )

    @property
    def cors_origins_list(self) -> list[str]:
        return [o.strip() for o in self.CORS_ORIGINS.split(",") if o.strip()]


settings = Settings()

if not settings.SECRET_KEY:
    # Sin clave configurada se genera una aleatoria: funciona en local, pero las sesiones
    # se cierran cada vez que se reinicia el servidor.
    settings.SECRET_KEY = secrets.token_urlsafe(48)
    warnings.warn(
        "SECRET_KEY no está definida: se ha generado una temporal. "
        "Copia backend/.env.example a backend/.env y pon una clave propia.",
        stacklevel=1,
    )
