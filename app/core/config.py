from pathlib import Path

from pydantic import AliasChoices, Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    chat_model_api_key: str = Field(
        validation_alias=AliasChoices("chat_model_api_key", "gemini_api_key")
    )
    chat_model: str = "gemini-3.6-flash"
    chat_model_provider: str = "google_genai"
    chat_model_timeout: float = Field(default=60, gt=0)
    chat_model_max_retries: int = Field(default=3, ge=1)
    embedding_model: str = "gemini-embedding-001"
    embedding_dimensions: int = 768
    database_url: str
    max_distance: float = 0.25

    @field_validator("database_url")
    @classmethod
    def use_psycopg(cls, url: str) -> str:
        if url.startswith("postgresql://"):
            return url.replace("postgresql://", "postgresql+psycopg://", 1)
        return url

    model_config = SettingsConfigDict(
        env_file=BASE_DIR / ".env", case_sensitive=False, extra="ignore"
    )


settings = Settings()
