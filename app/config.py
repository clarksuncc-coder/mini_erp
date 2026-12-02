from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    port: int = 8787
    jwt_secret: str = "change-me-in-dev-mini-erp-secret"
    database_url: str = "sqlite:///./mini_erp.db"
    jwt_expire_minutes: int = 480
    jwt_algorithm: str = "HS256"


@lru_cache
def get_settings() -> Settings:
    return Settings()
