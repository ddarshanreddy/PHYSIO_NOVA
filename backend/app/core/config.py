"""Centralized environment-driven configuration for the PHYSIO_NOVA backend."""

from functools import lru_cache
from typing import List, Optional

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", case_sensitive=True, extra="ignore"
    )

    # --- Application ---
    PROJECT_NAME: str = "PHYSIO_NOVA"
    VERSION: str = "0.1.0"
    API_V1_STR: str = "/api/v1"
    ENVIRONMENT: str = Field(default="development")

    # --- Server ---
    HOST: str = "0.0.0.0"
    PORT: int = 8000

    # --- CORS ---
    FRONTEND_URL: str = "http://localhost:3000"
    CORS_ORIGINS: List[str] = ["http://localhost:3000", "http://127.0.0.1:3000"]

    # --- Database ---
    DATABASE_URL: str = "postgresql+asyncpg://postgres:password@localhost:5432/physio_nova_dev"
    DB_POOL_SIZE: int = 10
    DB_MAX_OVERFLOW: int = 20
    DB_ECHO: bool = False

    # --- Security ---
    JWT_SECRET_KEY: str = "insecure-change-this-in-production"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 15
    REFRESH_TOKEN_EXPIRE_DAYS: int = 14
    PASSWORD_MIN_LENGTH: int = 8

    # Cookie session settings (httpOnly; SameSite=Lax keeps cross-port
    # localhost dev working while blocking cross-site POSTs).
    ACCESS_COOKIE_NAME: str = "pn_access"
    REFRESH_COOKIE_NAME: str = "pn_refresh"
    REFRESH_COOKIE_PATH: str = "/api/v1/auth"
    COOKIE_SECURE: Optional[bool] = None  # None -> derive from ENVIRONMENT
    COOKIE_SAMESITE: str = "lax"

    # --- Rate limiting (in-memory; per-process) ---
    RATE_LIMIT_LOGIN_ATTEMPTS: int = 5
    RATE_LIMIT_LOGIN_WINDOW_SECONDS: int = 60
    RATE_LIMIT_RESET_ATTEMPTS: int = 3
    RATE_LIMIT_RESET_WINDOW_SECONDS: int = 900

    # --- Password reset ---
    PASSWORD_RESET_EXPIRE_MINUTES: int = 30

    # --- File storage ---
    STORAGE_BACKEND: str = "local"  # local | s3
    STORAGE_LOCAL_ROOT: str = "./storage"
    STORAGE_MAX_VIDEO_BYTES: int = 500 * 1024 * 1024  # 500 MB
    STORAGE_MAX_IMAGE_BYTES: int = 10 * 1024 * 1024  # 10 MB
    STORAGE_ALLOWED_VIDEO_TYPES: List[str] = [
        "video/mp4",
        "video/quicktime",
        "video/x-msvideo",
        "video/webm",
    ]
    S3_ENDPOINT_URL: Optional[str] = None
    S3_BUCKET: Optional[str] = None
    S3_ACCESS_KEY_ID: Optional[str] = None
    S3_SECRET_ACCESS_KEY: Optional[str] = None
    S3_REGION: str = "us-east-1"
    SIGNED_URL_EXPIRE_SECONDS: int = 600

    # --- Email (password reset etc.) ---
    EMAIL_BACKEND: str = "console"  # console | smtp
    SMTP_HOST: Optional[str] = None
    SMTP_PORT: int = 587
    SMTP_USER: Optional[str] = None
    SMTP_PASSWORD: Optional[str] = None

    # --- AI engine integration (future phase) ---
    AI_ENGINE_URL: str = "http://localhost:8010"
    AI_MODEL_VERSION: str = "unset"

    # --- Seed ---
    SEED_ADMIN_EMAIL: str = "admin@physionova.health"
    SEED_ADMIN_PASSWORD: str = "ChangeMeAdmin123!"

    # --- WebSockets ---
    WS_HEARTBEAT_SECONDS: int = 30

    @field_validator("CORS_ORIGINS", mode="before")
    @classmethod
    def _split_origins(cls, value):
        if isinstance(value, str):
            return [
                origin.strip()
                for origin in value.strip("[]").replace('"', "").split(",")
                if origin.strip()
            ]
        return value

    @property
    def is_production(self) -> bool:
        return self.ENVIRONMENT.lower() == "production"

    @property
    def secure_cookies(self) -> bool:
        if self.COOKIE_SECURE is not None:
            return self.COOKIE_SECURE
        return self.is_production

    @property
    def allowed_origins(self) -> List[str]:
        origins = list(self.CORS_ORIGINS) or [self.FRONTEND_URL]
        if self.FRONTEND_URL not in origins:
            origins.append(self.FRONTEND_URL)
        return origins


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
