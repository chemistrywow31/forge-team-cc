"""Application configuration loaded from environment variables."""

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime configuration for the Litmus service."""

    model_config = SettingsConfigDict(
        env_prefix="LITMUS_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    database_url: str = "postgresql+psycopg://litmus:litmus@localhost:5432/litmus"
    debug: bool = False
    log_level: str = "INFO"
