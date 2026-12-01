from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "postgresql+psycopg://postgres:postgres@localhost:5432/invoices"
    redis_url: str = "redis://localhost:6379/0"
    storage_dir: Path = Path("./storage")
    max_upload_bytes: int = 10 * 1024 * 1024
    allowed_content_types: tuple[str, ...] = ("application/pdf", "text/plain")

    # Extraction: "rules" works offline; "llm" uses Claude and falls back to rules on failure.
    extractor: str = "rules"
    anthropic_api_key: str | None = None
    anthropic_model: str = "claude-sonnet-5-5"

    celery_always_eager: bool = False


@lru_cache
def get_settings() -> Settings:
    return Settings()
