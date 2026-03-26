from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic import AliasChoices, Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="MONEY_CACHE_",
        env_file=".env",
        env_file_encoding="utf-8",
        populate_by_name=True,
    )

    database_url: str = Field(
        default="sqlite:///money-cache.db",
        validation_alias=AliasChoices("database_url", "MONEY_CACHE_DATABASE_URL"),
    )
    artifact_root: Path = Field(
        default=Path("./artifacts"),
        validation_alias=AliasChoices("artifact_root", "MONEY_CACHE_ARTIFACT_ROOT"),
    )
    admin_token: str = Field(
        default="change-me",
        validation_alias=AliasChoices("admin_token", "MONEY_CACHE_ADMIN_TOKEN"),
    )
    default_cooldown_minutes: int = 180
    default_daily_max_attempts: int = 2
    global_pause: bool = False


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()

