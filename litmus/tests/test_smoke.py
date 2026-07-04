"""Smoke tests: package importable and config loads without error."""

import litmus
from litmus.config import Settings


def test_package_importable() -> None:
    """litmus package can be imported."""
    assert litmus is not None


def test_config_loads_defaults() -> None:
    """Settings() instantiates successfully with default values."""
    settings = Settings()
    assert settings.database_url.startswith("postgresql")
    assert settings.log_level == "INFO"
