"""Application configuration loaded from environment variables."""

from __future__ import annotations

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

    # BC6 (spec §12 D-4): email deep-link is the minimum notification channel
    # and a deployment precondition, not optional.  Must be set before startup;
    # see check_bc6_startup_config().
    email_deep_link_base_url: str | None = None


def check_bc6_startup_config(settings: Settings) -> None:
    """Enforce the BC6 email deep-link deployment precondition.

    BC6 (spec §8.3, §12 D-4): the system must maintain at minimum an email
    deep-link to the specific inbox item.  This is a deployment precondition,
    not optional.  Call this function at application startup (e.g. in the
    FastAPI lifespan) before serving requests.

    Args:
        settings: Instantiated Settings to validate.

    Raises:
        ValueError: If LITMUS_EMAIL_DEEP_LINK_BASE_URL is not configured.
    """
    if not settings.email_deep_link_base_url:
        raise ValueError(
            "BC6 deployment precondition not met: "
            "LITMUS_EMAIL_DEEP_LINK_BASE_URL is not set. "
            "Email deep-link is the minimum notification channel (spec §8.3, §12 D-4). "
            "Set this env var to the base URL for inbox deep-links before starting the service."
        )
