"""Validated, non-secret application configuration."""

from dataclasses import dataclass
import os


_ALLOWED_ENVIRONMENTS = {"development", "test", "production"}
_ALLOWED_LOG_LEVELS = {"DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"}


@dataclass(frozen=True, slots=True)
class Settings:
    """Runtime settings. Secret credentials are deliberately not represented here."""

    environment: str
    log_level: str


def get_settings() -> Settings:
    """Load and validate safe runtime settings from environment variables."""
    environment = os.getenv("QUANTLAB_ENV", "development").strip().lower()
    log_level = os.getenv("QUANTLAB_LOG_LEVEL", "INFO").strip().upper()

    if environment not in _ALLOWED_ENVIRONMENTS:
        raise ValueError("QUANTLAB_ENV must be development, test, or production")
    if log_level not in _ALLOWED_LOG_LEVELS:
        raise ValueError("QUANTLAB_LOG_LEVEL must be a standard log level")

    return Settings(environment=environment, log_level=log_level)
