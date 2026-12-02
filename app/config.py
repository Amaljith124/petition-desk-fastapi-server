"""Every setting and secret of the AI server. Read only through `settings`, never os.getenv elsewhere."""

from functools import lru_cache
from typing import List, Literal

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", case_sensitive=True, extra="ignore")

    # ── App ──────────────────────────────────────────────
    APP_NAME: str = "Petition Desk AI"
    APP_VERSION: str = "1.0.0"
    ENV: Literal["development", "staging", "production"] = "development"
    DEBUG: bool = False
    API_PREFIX: str = "/api"
    HOST: str = "0.0.0.0"
    PORT: int = 8000
    WORKERS: int = 1
    OPERATIONAL_TESTING: bool = False

    # ── Database (read-only vector search) ───────────────
    DB_HOST: str = "localhost"
    DB_PORT: int = 5432
    DB_USER: str = "postgres"
    DB_PASSWORD: str = ""
    DB_NAME: str = "petition_desk"
    DB_POOL_SIZE: int = 5
    DB_MAX_OVERFLOW: int = 5
    DB_POOL_TIMEOUT: int = 30
    DB_POOL_RECYCLE: int = 1800

    # ── LLM ──────────────────────────────────────────────
    GOOGLE_API_KEY: str = ""
    PRIMARY_MODEL: str = "gemini-2.5-flash"
    BACKUP_MODEL: str = "gemini-2.5-flash-lite"
    EXTRACTION_MODEL: str = "gemini-2.5-flash"  # needs vision; keep the stronger model
    DEPARTMENT_MODEL: str = "gemini-2.5-flash"
    CHATBOT_MODEL: str = "gemini-2.5-flash"
    TEMPERATURE: float = 0.1
    MAX_TOKENS: int = 4096
    LLM_TIMEOUT_SECONDS: int = 90

    # ── Embeddings / vector search ───────────────────────
    EMBEDDING_MODEL: str = "gemini-embedding-001"
    EMBEDDING_DIMENSIONS: int = 768  # must equal vector(768) in the Node schema
    EMBEDDING_BATCH_SIZE: int = 50
    SIMILARITY_TOP_K: int = 4
    SIMILARITY_THRESHOLD: float = 0.45  # cosine similarity below this is ignored

    # ── Node server (owner of the database) ──────────────
    NODE_API_URL: str = "http://localhost:4000"
    AGENT_SECRET_KEY: str = ""
    NODE_REQUEST_TIMEOUT: int = 60

    # ── Images ───────────────────────────────────────────
    MAX_IMAGE_BYTES: int = 10 * 1024 * 1024
    # ── Chatbot ──────────────────────────────────────────
    CHAT_MAX_STEPS: int = 8  # graph recursion limit per visitor message

    # ── CORS ─────────────────────────────────────────────
    ALLOWED_ORIGINS: List[str] = ["http://localhost:3000"]

    @property
    def DATABASE_URL(self) -> str:
        return f"postgresql+asyncpg://{self.DB_USER}:{self.DB_PASSWORD}@{self.DB_HOST}:{self.DB_PORT}/{self.DB_NAME}"


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
