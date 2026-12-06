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
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 15
    REFRESH_TOKEN_EXPIRE_DAYS: int = 14
    MAX_FAILED_LOGINS: int = 5
    LOCKOUT_MINUTES: int = 15
    ALLOWED_ORIGINS: List[str] = ["http://localhost:3000", "http://127.0.0.1:3000"]

    # Optional OAuth 2.0
    OAUTH_GOOGLE_CLIENT_ID: Optional[str] = None
    OAUTH_GOOGLE_CLIENT_SECRET: Optional[str] = None
    OAUTH_GITHUB_CLIENT_ID: Optional[str] = None
    OAUTH_GITHUB_CLIENT_SECRET: Optional[str] = None

    # Storage & Document Processing
    STORAGE_DIR: str = os.path.abspath("./storage")
    MAX_FILE_SIZE_MB: int = 50
    ALLOWED_FILE_TYPES: List[str] = ["application/pdf"]
    DOCLING_ENABLED: bool = True
    DOCLING_DO_OCR: bool = False
    DOCLING_IMAGES_SCALE: float = 2.0
    MAX_LLM_FIGURES: int = 10
    MAX_FIGURE_EDGE_PX: int = 1024
    MIN_FIGURE_EDGE_PX: int = 150
    FIGURE_STORAGE_FORMAT: str = "WEBP"  # WEBP, JPEG, or PNG
    FIGURE_IMAGE_QUALITY: int = 85

    # Database & Redis
    DATABASE_URL: str = "postgresql+asyncpg://prism:prism_password@localhost:5433/prism_db"
    SYNC_DATABASE_URL: str = "postgresql://prism:prism_password@localhost:5433/prism_db"
    REDIS_URL: str = "redis://localhost:6379/0"

    # Primary LLM Provider Configuration (Flagship Multimodal Comprehension)
    LLM_PROVIDER: str = "mock"  # options: mock, gemini, ollama, openai, anthropic
    LLM_MODEL: str = "gpt-4o-mini"
    LLM_API_KEY: Optional[str] = "mock_key"
    LLM_THINKING_MODE: str = "medium"  # options: off, low, medium, high

    # Fast / Secondary Tier LLM Configuration (Math, Related Works, Lightweight Tasks)
    LLM_FAST_PROVIDER: Optional[str] = None
    LLM_FAST_MODEL: Optional[str] = None
    LLM_FAST_API_KEY: Optional[str] = None

    # Local Ollama Runtime Limits
    OLLAMA_BASE_URL: str = "http://localhost:11434"
    OLLAMA_NUM_CTX: int = 24576
    OLLAMA_MAX_CONCURRENCY: int = 1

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
