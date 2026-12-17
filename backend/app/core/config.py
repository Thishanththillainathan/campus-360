from pathlib import Path

from pydantic import field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT_ENV_FILE = Path(__file__).resolve().parents[3] / ".env"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=ROOT_ENV_FILE,
        env_file_encoding="utf-8",
        extra="ignore",
    )

    ENVIRONMENT: str = "development"
    DATABASE_URL: str = "postgresql+psycopg://campus360:campus360@localhost:5435/campus360"
    JWT_SECRET_KEY: str = "change-me-in-production"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    CORS_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173"
    RATE_LIMIT_ENABLED: bool = True

    # Transactional Email (Resend) & Automation
    RESEND_API_KEY: str = ""
    EMAIL_FROM: str = "Campus 360 <onboarding@resend.dev>"
    EMAIL_MODE: str = "auto"  # "auto" | "mock" | "resend"
    FRONTEND_URL: str = "http://localhost:5173"
    BACKEND_URL: str = "http://localhost:8002"
    EMAIL_VERIFICATION_EXPIRE_MINUTES: int = 1440
    PASSWORD_RESET_EXPIRE_MINUTES: int = 30
    DEADLINE_REMINDER_INTERVALS_DAYS: str = "7,3,1"
    REMINDER_TIMEZONE: str = "UTC"
    ADMIN_REPORT_INTERVAL_HOURS: int = 24
    EMAIL_SCHEDULER_ENABLED: bool = True
    EMAIL_SCHEDULER_POLL_SECONDS: int = 60
    EMAIL_MAX_RETRIES: int = 3

    @field_validator("JWT_SECRET_KEY")
    @classmethod
    def validate_production_secret(cls, value: str, info) -> str:
        env = info.data.get("ENVIRONMENT", "development")
        if env == "production" and (
            not value or "change-me" in value.lower() or len(value) < 32
        ):
            raise ValueError(
                "Production JWT_SECRET_KEY must be set via environment variable and be >= 32 characters"
            )
        return value

    @field_validator("DATABASE_URL", mode="before")
    @classmethod
    def normalize_database_url(cls, value: str) -> str:
        if value.startswith("postgres://"):
            return value.replace("postgres://", "postgresql+psycopg://", 1)
        if value.startswith("postgresql://") and "+psycopg" not in value:
            return value.replace("postgresql://", "postgresql+psycopg://", 1)
        return value

    @field_validator("FRONTEND_URL", "BACKEND_URL")
    @classmethod
    def validate_http_url(cls, value: str) -> str:
        cleaned = value.strip().rstrip("/")
        if not (cleaned.startswith("http://") or cleaned.startswith("https://")):
            raise ValueError("URL must start with http:// or https://")
        return cleaned

    @field_validator("EMAIL_FROM")
    @classmethod
    def validate_email_from(cls, value: str) -> str:
        if "\r" in value or "\n" in value:
            raise ValueError("EMAIL_FROM must not contain newline characters")
        cleaned = value.strip()
        if "@" not in cleaned:
            raise ValueError("EMAIL_FROM must be a valid sender address")
        return cleaned

    @field_validator("EMAIL_MODE")
    @classmethod
    def validate_email_mode(cls, value: str) -> str:
        mode = value.strip().lower()
        if mode not in {"auto", "mock", "resend"}:
            raise ValueError("EMAIL_MODE must be one of: auto, mock, resend")
        return mode

    @model_validator(mode="after")
    def validate_email_provider_settings(self) -> "Settings":
        if self.ENVIRONMENT == "production" and self.EMAIL_MODE == "resend" and not self.RESEND_API_KEY.strip():
            raise ValueError("RESEND_API_KEY must be configured when EMAIL_MODE=resend in production")
        return self

    @property
    def cors_origin_list(self) -> list[str]:
        origins = [
            origin.strip().rstrip("/")
            for origin in self.CORS_ORIGINS.split(",")
            if origin.strip()
        ]
        prod_origin = "https://campus360-web-h044.onrender.com"
        if prod_origin not in origins:
            origins.append(prod_origin)
        return origins

    @property
    def deadline_reminder_intervals(self) -> list[int]:
        parsed: set[int] = set()
        for part in self.DEADLINE_REMINDER_INTERVALS_DAYS.split(","):
            part = part.strip()
            if part.isdigit() and int(part) >= 0:
                parsed.add(int(part))
        return sorted(parsed, reverse=True) or [7, 3, 1]

    @property
    def effective_email_mode(self) -> str:
        if self.EMAIL_MODE == "mock":
            return "mock"
        if self.EMAIL_MODE == "resend":
            return "resend" if self.RESEND_API_KEY.strip() else "mock"
        return "resend" if self.RESEND_API_KEY.strip() else "mock"


settings = Settings()
