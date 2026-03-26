"""Application configuration using pydantic-settings."""

from functools import lru_cache
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # Environment
    environment: Literal["development", "staging", "production"] = "development"
    debug: bool = False
    log_level: str = "INFO"

    # Security
    secret_key: str = "change-this-in-production"
    allowed_origins: str = "http://localhost:3000,http://localhost:8000"

    # Database
    database_url: str = "postgresql://localhost:5432/reaper"

    # Redis
    redis_url: str = "redis://localhost:6379/0"

    # LLM APIs
    anthropic_api_key: str = ""
    openai_api_key: str = ""

    # YouTube
    youtube_client_id: str = ""
    youtube_client_secret: str = ""

    # Google APIs
    google_application_credentials: str = ""

    # Data Sources
    dataforseo_login: str = ""
    dataforseo_password: str = ""
    attio_api_key: str = ""
    se_ranking_api_key: str = ""

    # Sentry (optional)
    sentry_dsn: str = ""

    @property
    def allowed_origins_list(self) -> list[str]:
        """Parse allowed origins from comma-separated string."""
        return [origin.strip() for origin in self.allowed_origins.split(",")]

    @property
    def is_production(self) -> bool:
        return self.environment == "production"


@lru_cache
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()


settings = get_settings()
