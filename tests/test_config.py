"""Runtime configuration validation tests."""

import pytest

from quantlab.config import get_settings


def test_defaults_are_safe_for_local_development(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("QUANTLAB_ENV", raising=False)
    monkeypatch.delenv("QUANTLAB_LOG_LEVEL", raising=False)

    settings = get_settings()

    assert settings.environment == "development"
    assert settings.log_level == "INFO"


def test_environment_is_normalized(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("QUANTLAB_ENV", " TEST ")
    monkeypatch.setenv("QUANTLAB_LOG_LEVEL", " warning ")

    settings = get_settings()

    assert settings.environment == "test"
    assert settings.log_level == "WARNING"


def test_unknown_environment_is_rejected(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("QUANTLAB_ENV", "staging")

    with pytest.raises(ValueError, match="QUANTLAB_ENV"):
        get_settings()


def test_unknown_log_level_is_rejected(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("QUANTLAB_LOG_LEVEL", "TRACE")

    with pytest.raises(ValueError, match="QUANTLAB_LOG_LEVEL"):
        get_settings()
