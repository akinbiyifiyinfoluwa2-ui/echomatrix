"""Runtime configuration validation tests."""

import pytest

from quantlab.config import get_settings


def test_defaults_are_safe_for_local_development(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("QUANTLAB_ENV", raising=False)
    monkeypatch.delenv("QUANTLAB_LOG_LEVEL", raising=False)
    monkeypatch.delenv("SUPABASE_URL", raising=False)
    monkeypatch.delenv("SUPABASE_SECRET_KEY", raising=False)
    settings = get_settings()
    assert settings.environment == "development"
    assert settings.log_level == "INFO"
    assert not settings.supabase_configured


def test_supabase_credentials_must_be_paired(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("SUPABASE_URL", "https://project-ref.supabase.co")
    monkeypatch.delenv("SUPABASE_SECRET_KEY", raising=False)
    with pytest.raises(ValueError, match="configured together"):
        get_settings()


def test_supabase_url_must_be_https_project_url(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("SUPABASE_URL", "http://project-ref.supabase.co")
    monkeypatch.setenv("SUPABASE_SECRET_KEY", "test-secret")
    with pytest.raises(ValueError, match="HTTPS Supabase"):
        get_settings()


def test_supabase_secret_is_not_in_settings_repr(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("SUPABASE_URL", "https://project-ref.supabase.co")
    monkeypatch.setenv("SUPABASE_SECRET_KEY", "test-secret")
    settings = get_settings()
    assert settings.supabase_configured
    assert "test-secret" not in repr(settings)


def test_environment_is_normalized(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("QUANTLAB_ENV", " TEST ")
    monkeypatch.setenv("QUANTLAB_LOG_LEVEL", " warning ")
    assert get_settings().environment == "test"
    assert get_settings().log_level == "WARNING"


def test_unknown_environment_is_rejected(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("QUANTLAB_ENV", "staging")
    with pytest.raises(ValueError, match="QUANTLAB_ENV"):
        get_settings()


def test_unknown_log_level_is_rejected(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("QUANTLAB_LOG_LEVEL", "TRACE")
    with pytest.raises(ValueError, match="QUANTLAB_LOG_LEVEL"):
        get_settings()


def test_production_requires_admin_and_vault_secrets(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("QUANTLAB_ENV", "production")
    monkeypatch.delenv("QUANTLAB_ADMIN_TOKEN", raising=False)
    monkeypatch.delenv("QUANTLAB_VAULT_KEY", raising=False)
    with pytest.raises(ValueError, match="QUANTLAB_ADMIN_TOKEN"):
        get_settings()

    monkeypatch.setenv("QUANTLAB_ADMIN_TOKEN", "test-admin-token")
    with pytest.raises(ValueError, match="QUANTLAB_VAULT_KEY"):
        get_settings()


def test_admin_and_vault_secrets_are_not_in_settings_repr(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("QUANTLAB_ADMIN_TOKEN", "test-admin-token")
    monkeypatch.setenv("QUANTLAB_VAULT_KEY", "test-vault-key")
    settings = get_settings()
    assert settings.admin_auth_configured
    assert settings.vault_configured
    assert "test-admin-token" not in repr(settings)
    assert "test-vault-key" not in repr(settings)
