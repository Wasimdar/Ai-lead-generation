from pydantic import field_validator
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings with validation. Fails fast on missing/invalid env vars."""

    serper_api_key: str
    ollama_base_url: str = "http://10.5.0.15:11434/api"
    qwen_model: str = "qwen2.5:14b"
    database_url: str  # postgresql://user:password@host:port/database
    validkit_api_key: str | None = None  # Optional: set VALIDKIT_API_KEY in .env for email validation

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