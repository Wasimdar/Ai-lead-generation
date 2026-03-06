from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    serper_api_key: str
    ollama_base_url: str = "http://10.5.0.15:11434/api"
    qwen_model: str = "qwen2.5:14b"
    # PostgreSQL with pgvector - REQUIRED
    # Format: postgresql://user:password@host:port/database
    # Example: postgresql://postgres:password@localhost:5432/ai_leads
    database_url: str  # Must be set in .env file

    class Config:
        env_file = ".env"

settings = Settings()