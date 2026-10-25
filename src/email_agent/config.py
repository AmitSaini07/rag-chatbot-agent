"""
Settings
--------
All configuration comes from environment variables or a `.env` file.
Use `get_settings()` anywhere in the code to read them.
"""
from functools import lru_cache
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    llm_provider: Literal["openai", "gemini"] = "openai"

    openai_api_key: str = ""
    openai_model: str = "gpt-4o"

    gemini_api_key: str = ""
    gemini_model: str = "gemini-2.5-flash"

    temperature: float = 0.4
    max_rewrite_attempts: int = 2
    request_timeout: int = 20


@lru_cache
def get_settings() -> Settings:
    return Settings()
