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
    API_KEY_ENCRYPTION_KEY: Optional[str] = None
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 15
    REFRESH_TOKEN_EXPIRE_DAYS: int = 14
    MAX_FAILED_LOGINS: int = 5
    LOCKOUT_MINUTES: int = 15
    ALLOWED_ORIGINS: List[str] = ["http://localhost:3000", "http://127.0.0.1:3000"]
    COOKIE_DOMAIN: Optional[str] = None
    COOKIE_SAMESITE: str = "lax"
    TURNSTILE_SECRET_KEY: Optional[str] = None
    TURNSTILE_ALLOWED_HOSTNAMES: Optional[str] = None

    # Optional OAuth 2.0
    OAUTH_GOOGLE_CLIENT_ID: Optional[str] = None
    OAUTH_GOOGLE_CLIENT_SECRET: Optional[str] = None
    OAUTH_GITHUB_CLIENT_ID: Optional[str] = None
    OAUTH_GITHUB_CLIENT_SECRET: Optional[str] = None

    # Storage & Document Processing
    STORAGE_BACKEND: str = "local"  # local | s3
    STORAGE_DIR: str = os.path.abspath("./storage")
    S3_ENDPOINT_URL: Optional[str] = None
    S3_REGION: Optional[str] = None
    S3_BUCKET_NAME: str = "prism-papers"
    S3_ACCESS_KEY_ID: Optional[str] = None
    S3_SECRET_ACCESS_KEY: Optional[str] = None
    # Neon Object Storage standard AWS S3 env vars (injected by `neon deploy` / `neon env pull`)
    AWS_ENDPOINT_URL_S3: Optional[str] = None
    AWS_REGION: Optional[str] = None
    AWS_ACCESS_KEY_ID: Optional[str] = None
    AWS_SECRET_ACCESS_KEY: Optional[str] = None
    S3_PRESIGNED_TTL_SECONDS: int = 300
    MAX_FILE_SIZE_MB: int = 50
    ALLOWED_FILE_TYPES: List[str] = ["application/pdf"]
    PDF_PARSER_BACKEND: str = "auto"  # auto | docling | llamaparse
    DOCLING_ENABLED: bool = True
    LLAMAPARSE_API_KEY: Optional[str] = None
    LLAMAPARSE_BASE_URL: str = "https://api.cloud.llamaindex.ai"
    LLAMAPARSE_TIER: str = "cost_effective"
    LLAMAPARSE_VERSION: str = "latest"
    LLAMAPARSE_TIMEOUT_SECONDS: float = 180.0
    LLAMAPARSE_POLL_INTERVAL_SECONDS: float = 2.0
    DOCLING_DO_OCR: bool = False
    DOCLING_DO_FORMULA_ENRICHMENT: bool = True
    DOCLING_IMAGES_SCALE: float = 2.0
    DOCLING_MAX_NUM_PAGES: int = 200
    MAX_EXTRACTED_CITATIONS: int = 500
    MAX_EXTRACTED_EQUATIONS: int = 10
    MIN_SUMMARY_SECTIONS: int = 4
    MAX_SUMMARY_SECTIONS: int = 8
    PLANNER_TOOL_TIMEOUT_SECONDS: float = 6.0
    PLANNER_EXTERNAL_SEARCH_ENABLED: bool = True
    PLANNER_WEB_SEARCH_ENABLED: bool = True
    PLANNER_MAX_SEARCH_QUERIES: int = 3
    MAX_LLM_FIGURES: int = 10
    MAX_FIGURE_EDGE_PX: int = 1024
    MIN_FIGURE_EDGE_PX: int = 150
    FIGURE_STORAGE_FORMAT: str = "WEBP"  # WEBP, JPEG, or PNG
    FIGURE_IMAGE_QUALITY: int = 85

    # Durable Split-Plane Job Dispatch (inprocess | qstash)
    JOB_DISPATCHER: str = "inprocess"
    # Non-terminal jobs older than this are treated as orphaned and marked FAILED
    JOB_STALE_AFTER_MINUTES: int = 60
    QSTASH_URL: str = "https://qstash.upstash.io"
    QSTASH_TOKEN: Optional[str] = None
    PUBLIC_BACKEND_URL: Optional[str] = None
    INTERNAL_WORKER_SECRET: Optional[str] = None

    # DoW Guardrails & AI Gateway
    MAX_PROMPT_CHARS: int = 64000
    LLM_MAX_OUTPUT_TOKENS: int = 16384
    DAILY_ANALYSIS_LIMIT_PER_USER: int = 25
    AI_GATEWAY_BASE_URL: Optional[str] = None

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

    @property
    def resolved_s3_endpoint_url(self) -> Optional[str]:
        val = (self.S3_ENDPOINT_URL or self.AWS_ENDPOINT_URL_S3 or "").strip()
        return val or None

    @property
    def resolved_s3_region(self) -> str:
        val = (self.S3_REGION or self.AWS_REGION or "ap-southeast-1").strip()
        return val or "ap-southeast-1"

    @property
    def resolved_s3_bucket_name(self) -> Optional[str]:
        val = (self.S3_BUCKET_NAME or "").strip()
        return val or None

    @property
    def resolved_s3_access_key_id(self) -> Optional[str]:
        val = (self.S3_ACCESS_KEY_ID or self.AWS_ACCESS_KEY_ID or "").strip()
        return val or None

    @property
    def resolved_s3_secret_access_key(self) -> Optional[str]:
        val = (self.S3_SECRET_ACCESS_KEY or self.AWS_SECRET_ACCESS_KEY or "").strip()
        return val or None

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )

    def validate_production_security(self) -> None:
        """Fail fast when running in production with insecure default secrets."""
        if self.ENVIRONMENT.strip().lower() != "production":
            return
        if (
            not self.SECRET_KEY
            or self.SECRET_KEY == "prism_secret_key_change_in_production"
            or len(self.SECRET_KEY) < 32
        ):
            raise RuntimeError(
                "Production startup blocked: SECRET_KEY must be set to a random value >= 32 characters."
            )
        if self.JOB_DISPATCHER.strip().lower() == "qstash" and not self.INTERNAL_WORKER_SECRET:
            raise RuntimeError(
                "Production startup blocked: INTERNAL_WORKER_SECRET must be set when JOB_DISPATCHER=qstash."
            )
        if self.PDF_PARSER_BACKEND.strip().lower() == "llamaparse" and not (self.LLAMAPARSE_API_KEY or "").strip():
            raise RuntimeError(
                "Production startup blocked: LLAMAPARSE_API_KEY must be set when PDF_PARSER_BACKEND=llamaparse."
            )


settings = Settings()
os.makedirs(settings.STORAGE_DIR, exist_ok=True)
