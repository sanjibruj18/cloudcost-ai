"""Application settings, read from environment variables or a local .env file."""
from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Every value can be overridden with an environment variable of the same name."""

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "CloudCost API"
    app_version: str = "0.1.0"
    app_env: str = "development"
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"
    mongodb_uri: str = ""            # filled in Step 5; never commit the real value
    mongodb_db_name: str = "cloudcost"
    mongodb_timeout_ms: int = 5000   # how long to wait for the database before failing
    max_upload_mb: int = 10
    jwt_secret: str = ""             # a long random value in .env (at least 32 characters); never commit it
    access_token_minutes: int = 60   # how long a login lasts

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    @property
    def max_upload_bytes(self) -> int:
        return self.max_upload_mb * 1024 * 1024


@lru_cache
def get_settings() -> Settings:
    return Settings()