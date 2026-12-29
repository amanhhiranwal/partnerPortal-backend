from functools import lru_cache
from typing import Annotated

from pydantic import field_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_name: str = "Partner Portal API"
    environment: str = "development"
    debug: bool = False

    database_url: str = (
        "postgresql+psycopg://postgres:postgres@localhost:5433/partner_portal"
    )
    cors_origins: Annotated[list[str], NoDecode] = ["http://localhost:5173"]

    # Auth
    secret_key: str = "change-me-in-production"
    access_token_minutes: int = 60 * 12
    google_client_id: str = ""

    # Local development seed data (python -m app.db.seed)
    seed_demo_password: str = ""

    @field_validator("cors_origins", mode="before")
    @classmethod
    def split_origins(cls, value):
        if isinstance(value, str):
            return [origin.strip() for origin in value.split(",") if origin.strip()]
        return value


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
