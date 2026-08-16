import os
from typing import List, Optional
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    PROJECT_NAME: str = "Prism"
    VERSION: str = "2.0.0"
    API_V1_STR: str = "/api/v1"
    
    # Environment & Security
    ENVIRONMENT: str = "development"
    LOG_LEVEL: str = "INFO"
    SECRET_KEY: str = "prism_secret_key_change_in_production"
    ALLOWED_ORIGINS: List[str] = ["http://localhost:3000", "http://127.0.0.1:3000"]
    
    # Storage
    STORAGE_DIR: str = os.path.abspath("./storage")
    MAX_FILE_SIZE_MB: int = 50
    ALLOWED_FILE_TYPES: List[str] = ["application/pdf"]
    
    # Database & Redis
    DATABASE_URL: str = "postgresql+asyncpg://prism:prism_password@localhost:5433/prism_db"
    SYNC_DATABASE_URL: str = "postgresql://prism:prism_password@localhost:5433/prism_db"
    REDIS_URL: str = "redis://localhost:6379/0"
    
    # LLM Provider Configuration
    LLM_PROVIDER: str = "mock"  # options: mock, openai, anthropic, gemini
    LLM_MODEL: str = "gpt-4o-mini"
    LLM_API_KEY: Optional[str] = "mock_key"
    
    # Embedding Configuration
    EMBEDDING_PROVIDER: str = "mock"  # options: mock, openai, huggingface
    EMBEDDING_MODEL: str = "text-embedding-3-small"
    EMBEDDING_API_KEY: Optional[str] = "mock_key"
    EMBEDDING_DIMENSION: int = 1536
    
    # External APIs
    SEMANTIC_SCHOLAR_API_KEY: Optional[str] = None
    
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )


settings = Settings()
os.makedirs(settings.STORAGE_DIR, exist_ok=True)
