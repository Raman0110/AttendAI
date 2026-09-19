from functools import lru_cache
from typing import Any
from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class AppSettings(BaseSettings):
    """Application settings loaded from environment variables and .env."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore"
    )

    # Database
    DATABASE_URL: str = "postgresql://postgres:P%40ssw0rd@localhost:5432/attendai"
    SQL_ECHO: bool = False

    # App
    APP_NAME: str = "AttendAI"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = True
    API_PREFIX: str = "/api"
    ALLOWED_ORIGINS: list[str] = Field(
        default_factory=lambda: ["http://localhost:3000", "http://localhost:4444", "http://127.0.0.1:4444", "http://localhost:5173", "http://127.0.0.1:5173", "http://localhost:8000", "http://127.0.0.1:8000"]
    )

    # Security & JWT
    SECRET_KEY: str = Field(
        default="81bbea4f-0e61-4b55-bf9f-c6b9799e13c4779c0dd7-afce-4da7-8c7e-02416b364ad9",
        description="Secret key for JWT token signing. Override in production!"
    )
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    # Attendance
    ATTENDANCE_LATE_CUTOFF: str = "09:00"

    # RabbitMQ (async email queue)
    RABBITMQ_URL: str = Field(
        default="amqp://guest:guest@localhost:5672/",
        description="RabbitMQ broker URL for async email queue",
    )
    EMAIL_WORKER_EMBEDDED: bool = Field(
        default=True,
        description="Run the email consumer inside the backend process (false = use start_email_worker.bat)",
    )

    # Password hashing
    PASSWORD_HASH_ROUNDS: int = 12

    # CORS
    CORS_ALLOW_CREDENTIALS: bool = True
    CORS_ALLOW_METHODS: list[str] = Field(default_factory=lambda: ["GET", "POST", "PUT", "DELETE", "PATCH", "OPTIONS"])
    CORS_ALLOW_HEADERS: list[str] = Field(default_factory=lambda: ["Authorization", "Content-Type", "X-Requested-With"])

    @field_validator("DEBUG", mode="before")
    @classmethod
    def parse_debug(cls, v: Any) -> bool:
        """Parse DEBUG from bool-like values or deployment mode strings."""
        if isinstance(v, str):
            value = v.strip().lower()
            if value in {"1", "true", "yes", "on", "debug", "development", "dev"}:
                return True
            if value in {"0", "false", "no", "off", "release", "production", "prod"}:
                return False
        return bool(v)

    @field_validator("SECRET_KEY")
    @classmethod
    def validate_secret_key(cls, v: str) -> str:
        """Ensure SECRET_KEY is not the default in production."""
        default_secrets = {
            "your-super-secret-key-change-in-production-please-use-environment-variable",
            "81bbea4f-0e61-4b55-bf9f-c6b9799e13c4779c0dd7-afce-4da7-8c7e-02416b364ad9",
        }
        if v in default_secrets:
            import os
            # Allow default only when DEBUG is explicitly true via env; otherwise warn
            debug_env = os.getenv("DEBUG", "true").strip().lower()
            if debug_env in {"0", "false", "no", "off", "production", "prod"}:
                raise ValueError("SECRET_KEY must be changed in production! Set a strong SECRET_KEY env variable.")
        return v

    @field_validator("ALLOWED_ORIGINS", mode="before")
    @classmethod
    def parse_allowed_origins(cls, v: Any) -> list[str]:
        """Parse ALLOWED_ORIGINS from string or list."""
        if isinstance(v, str):
            return [origin.strip() for origin in v.split(",") if origin.strip()]
        return v

    def get_jwt_settings(self) -> dict:
        """Return JWT-related settings as a dict."""
        return {
            "secret_key": self.SECRET_KEY,
            "algorithm": self.ALGORITHM,
            "access_token_expire_minutes": self.ACCESS_TOKEN_EXPIRE_MINUTES,
            "refresh_token_expire_days": self.REFRESH_TOKEN_EXPIRE_DAYS,
        }


@lru_cache()
def get_settings() -> AppSettings:
    """Get cached application settings."""
    return AppSettings()
