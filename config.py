"""Application settings loaded from environment variables and `.env`."""

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Configuration for the Druve Media Mini Lead Management API."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    DATABASE_URL: str = (
        "postgresql+psycopg2://postgres:postgres@localhost:5432/lead_management"
    )


settings = Settings()
