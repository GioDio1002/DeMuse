from functools import lru_cache
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(".env", "../.env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    database_url: str = "postgresql+psycopg://demuse:demuse@localhost:5432/demuse"
    llm_provider: Literal["mock", "ollama"] = "ollama"
    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "llama3:latest"
    ollama_timeout_seconds: float = Field(default=90.0, gt=0)
    search_adapter_timeout_seconds: float = Field(default=4.0, gt=0)


@lru_cache
def get_settings() -> Settings:
    return Settings()
