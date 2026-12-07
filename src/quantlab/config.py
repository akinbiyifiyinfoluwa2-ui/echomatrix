"""Validated application configuration with server-only secrets kept out of reprs."""

# ruff: noqa: I001
from dataclasses import dataclass, field
from os import getenv
from urllib.parse import urlparse


_ALLOWED_ENVIRONMENTS = {"development", "test", "production"}
_ALLOWED_LOG_LEVELS = {"DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"}


@dataclass(frozen=True, slots=True)
class Settings:
    """Runtime settings. Secret credentials are never exposed in representations."""

    environment: str
    log_level: str
    supabase_url: str | None = None
    supabase_secret_key: str | None = field(default=None, repr=False)

    @property
    def supabase_configured(self) -> bool:
        return bool(self.supabase_url and self.supabase_secret_key)


def get_settings() -> Settings:
    """Load and validate runtime settings from environment variables."""
    environment = getenv("QUANTLAB_ENV", "development").strip().lower()
    log_level = getenv("QUANTLAB_LOG_LEVEL", "INFO").strip().upper()
    supabase_url = os.getenv("SUPABASE_URL", "").strip().rstrip("/") or None
    supabase_secret_key = os.getenv("SUPABASE_SECRET_KEY", "").strip() or None

    if environment not in _ALLOWED_ENVIRONMENTS:
        raise ValueError("QUANTLAB_ENV must be development, test, or production")
    if log_level not in _ALLOWED_LOG_LEVELS:
        raise ValueError("QUANTLAB_LOG_LEVEL must be a standard log level")
    if bool(supabase_url) != bool(supabase_secret_key):
        raise ValueError("SUPABASE_URL and SUPABASE_SECRET_KEY must be configured together")
    if supabase_url:
        parsed = urlparse(supabase_url)
        if parsed.scheme != "https" or not parsed.netloc.endswith(".supabase.co"):
            raise ValueError("SUPABASE_URL must be an HTTPS Supabase project URL")

    return Settings(
        environment=environment,
        log_level=log_level,
        supabase_url=supabase_url,
        supabase_secret_key=supabase_secret_key,
    )
