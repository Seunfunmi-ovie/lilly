from functools import lru_cache
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application configuration loaded from environment variables or .env file."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "Lilly Pet Tracker"
    app_version: str = "1.0.0"
    environment: str = Field(default="development")
    debug: bool = Field(default=False)

    # Default SQLite for zero-config local dev; override with postgresql+psycopg2://... in production
    database_url: str = Field(default="sqlite:///./lilly.db")

    # Security & JWT
    secret_key: str = Field(default="change-me-in-production-lilly-pet-tracker-secret-key-32b")
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 30
    refresh_token_expire_days: int = 14
    email_verify_token_expire_hours: int = 24
    password_reset_token_expire_hours: int = 2

    # Rate limiting for login endpoint
    login_rate_limit_max_attempts: int = 10
    login_rate_limit_window_seconds: int = 300

    # CORS
    cors_origins: list[str] = Field(
        default=[
            "http://localhost:5173",
            "http://127.0.0.1:5173",
            "http://localhost:4173",
            "http://127.0.0.1:4173",
        ]
    )

    # Email / SMTP
    email_enabled: bool = False
    smtp_host: str = "localhost"
    smtp_port: int = 587
    smtp_username: str = ""
    smtp_password: str = ""
    smtp_from: str = "no-reply@lillypettracker.local"
    smtp_use_tls: bool = True

    # Background reminder scheduler
    scheduler_enabled: bool = True
    reminder_poll_interval_seconds: int = 60


@lru_cache
def get_settings() -> Settings:
    return Settings()
