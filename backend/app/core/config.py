from __future__ import annotations

from typing import List
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    PROJECT_NAME: str = "Property Rental Management System"
    API_V1_PREFIX: str = "/api/v1"
    VERSION: str = "1.0.0"

    DATABASE_URL: str = "sqlite:///./rental_local.db"

    JWT_SECRET: str = "dev-secret-change-in-production"
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRE_MINUTES: int = 1440

    CORS_ORIGINS: str = "http://localhost:5173,http://localhost:3000"

    GEMINI_API_KEY: str = ""
    GEMINI_MODEL: str = "gemini-3.5-flash-lite"

    EMAIL_MODE: str = "log"  # "log" | "resend" | "smtp"
    EMAIL_FROM: str = "noreply@propertyrental.local"
    RESEND_API_KEY: str = ""

    SMTP_HOST: str = ""
    SMTP_PORT: int = 587
    SMTP_USER: str = ""
    SMTP_PASSWORD: str = ""
    SMTP_USE_TLS: bool = True

    REMINDER_CRON_HOUR: int = 9
    REMINDER_CRON_MINUTE: int = 0
    ENABLE_SCHEDULER: bool = True

    @property
    def cors_origins_list(self) -> List[str]:
        return [o.strip() for o in self.CORS_ORIGINS.split(",") if o.strip()]


settings = Settings()
