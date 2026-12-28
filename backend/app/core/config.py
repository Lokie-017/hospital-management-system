from functools import lru_cache
from typing import Literal
from urllib.parse import quote_plus

from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import model_validator


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=("backend/.env", "../.env", ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "Hospital Management System"
    app_version: str = "0.1.0"
    api_v1_prefix: str = "/api/v1"
    database_url: str = "sqlite:///./hms.db"
    secret_key: str = "development-only-change-this-secret"
    jwt_access_token_expire_minutes: int = 30
    jwt_refresh_token_expire_days: int = 7
    smtp_host: str | None = None
    smtp_port: int = 587
    smtp_username: str | None = None
    smtp_password: str | None = None
    smtp_from_email: str = "noreply@example.com"
    smtp_use_tls: bool = True
    google_maps_api_key: str | None = None
    environment: Literal["development", "test", "production"] = "development"
    allowed_cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"
    postgres_host: str | None = None
    postgres_port: int = 5432
    postgres_db: str = "hms"
    postgres_user: str | None = None
    postgres_password: str | None = None

    @model_validator(mode="after")
    def assemble_postgres_url(self) -> "Settings":
        if self.postgres_host and self.postgres_user and self.postgres_password:
            user = quote_plus(self.postgres_user)
            password = quote_plus(self.postgres_password)
            database = quote_plus(self.postgres_db)
            self.database_url = (
                f"postgresql+psycopg://{user}:{password}@"
                f"{self.postgres_host}:{self.postgres_port}/{database}"
            )
        return self

    def validate_production_secret(self) -> None:
        if self.environment == "production" and (
            len(self.secret_key) < 32
            or self.secret_key.startswith("development")
        ):
            raise ValueError("SECRET_KEY must be at least 32 characters in production")


@lru_cache
def get_settings() -> Settings:
    return Settings()

