"""Application configuration loaded from environment variables."""

from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Central configuration for Tayyari AI backend (Groq-only LLM setup)."""

    model_config = SettingsConfigDict(
        env_file=(".env", "../.env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # Required LLM API key (Groq free tier)
    groq_api_key: str = ""

    # Groq Models
    model_smart: str = "openai/gpt-oss-120b"
    model_fast: str = "openai/gpt-oss-20b"
    model_verify: str = "qwen/qwen3.8-27b"

    # Database
    database_url: str = "sqlite+aiosqlite:///./tayyari.db"

    # Auth
    supabase_jwt_secret: str = ""
    dev_auth_bypass: bool = True

    # App
    cors_origins: str = "http://localhost:3000"
    log_level: str = "INFO"

    # Groq free-tier quota limits (per model)
    groq_rpm_limit: int = 10
    groq_rpd_limit: int = 100
    groq_tpm_limit: int = 8000
    groq_tpd_limit: int = 200000

    # Scraping caps
    scrape_max_bytes: int = 2 * 1024 * 1024
    scrape_timeout_seconds: float = 10.0


@lru_cache
def get_settings() -> Settings:
    """Return cached application settings."""
    return Settings()
