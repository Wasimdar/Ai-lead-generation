from pydantic import field_validator
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings with validation. All URLs and keys from .env."""

    # Required
    serper_api_key: str
    database_url: str  # postgresql://user:password@host:port/database

    # Ollama (local LLM). Use server root only (no /api); the ollama client adds /api/generate etc.
    ollama_base_url: str = "http://localhost:11434"
    qwen_model: str = "qwen2.5:14b"

    # Public API URL (for email tracking links, webhooks). Set in .env e.g. API_BASE_URL=http://localhost:8000
    api_base_url: str = "http://localhost:8000"

    # Optional external services
    validkit_api_key: str | None = None
    validkit_base_url: str = "https://api.validkit.com"
    serper_base_url: str = "https://google.serper.dev/search"
    serper_news_url: str = "https://google.serper.dev/news"

    @field_validator("database_url")
    @classmethod
    def validate_database_url(cls, v: str) -> str:
        if not v or not v.strip():
            raise ValueError("DATABASE_URL is required. Set it in .env")
        if not v.startswith(("postgresql://", "postgresql+psycopg2://")):
            raise ValueError(
                "DATABASE_URL must be a PostgreSQL URL (postgresql://user:pass@host:port/db)"
            )
        return v

    @field_validator("serper_api_key")
    @classmethod
    def validate_serper_key(cls, v: str) -> str:
        if not v or not v.strip():
            raise ValueError("SERPER_API_KEY is required for lead discovery. Set it in .env")
        return v

    class Config:
        env_file = ".env"
        extra = "ignore"  # Ignore unknown env vars


settings = Settings()