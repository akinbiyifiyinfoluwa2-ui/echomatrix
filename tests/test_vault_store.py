"""Tests for encrypted server-side provider credential persistence."""

import json

import pytest
from cryptography.fernet import Fernet

from quantlab.config import Settings
from quantlab.vault_store import (
    VaultStorageError,
    _delete,
    _load,
    _save,
)


def _settings() -> Settings:
    return Settings(
        environment="test",
        log_level="INFO",
        supabase_url="https://project-ref.supabase.co",
        supabase_secret_key="test-supabase-server-key",
        vault_key=Fernet.generate_key().decode("ascii"),
    )


def test_save_persists_ciphertext_not_plaintext(monkeypatch: pytest.MonkeyPatch) -> None:
    settings = _settings()
    captured = {}

    def fake_request(_settings, method, path, body=None, *, prefer=None):
        captured.update(method=method, path=path, body=body, prefer=prefer)
        return None

    monkeypatch.setattr("quantlab.vault_store._request", fake_request)
    _save(settings, {"gemini": {"api_key": "not-a-real-secret"}})

    assert captured["method"] == "POST"
    assert captured["path"] == "quantlab_secret_vault?on_conflict=id"
    assert captured["prefer"] == "resolution=merge-duplicates,return=minimal"
    assert "not-a-real-secret" not in captured["body"]["ciphertext"]
    assert captured["body"]["id"] == "provider_credentials"


def test_load_decrypts_server_side_document(monkeypatch: pytest.MonkeyPatch) -> None:
    settings = _settings()
    document = {"capital_com": {"api_key": "fake", "identifier": "demo", "password": "fake"}}
    from quantlab.vault import encrypt_document

    ciphertext = encrypt_document(json.dumps(document).encode(), settings.vault_key)
    monkeypatch.setattr(
        "quantlab.vault_store._request",
        lambda *_args, **_kwargs: [{"ciphertext": ciphertext}],
    )
    assert _load(settings) == document


def test_load_returns_empty_document_when_not_saved(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("quantlab.vault_store._request", lambda *_args, **_kwargs: [])
    assert _load(_settings()) == {}


def test_delete_targets_only_quantlab_vault_row(monkeypatch: pytest.MonkeyPatch) -> None:
    captured = {}
    monkeypatch.setattr(
        "quantlab.vault_store._request",
        lambda _settings, method, path, body=None, **_kwargs: captured.update(
            method=method, path=path
        ),
    )
    _delete(_settings())
    assert captured == {
        "method": "DELETE",
        "path": "quantlab_secret_vault?id=eq.provider_credentials",
    }


def test_save_fails_closed_without_supabase_settings() -> None:
    settings = Settings(environment="test", log_level="INFO")
    with pytest.raises(VaultStorageError, match="not configured"):
        _save(settings, {})


def test_save_rejects_unknown_provider() -> None:
    with pytest.raises(ValueError, match="Unknown provider"):
        _save(_settings(), {"unknown": {"api_key": "fake"}})


def test_save_rejects_incomplete_provider_fields() -> None:
    with pytest.raises(ValueError, match="incomplete or invalid"):
        _save(_settings(), {"capital_com": {"api_key": "fake"}})


def test_save_rejects_blank_provider_fields() -> None:
    with pytest.raises(ValueError, match="incomplete or invalid"):
        _save(_settings(), {"gemini": {"api_key": "  "}})


def test_save_rejects_non_object_document() -> None:
    with pytest.raises(ValueError, match="must be an object"):
        _save(_settings(), [])


def test_load_rejects_decrypted_document_with_unknown_provider(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    settings = _settings()
    from quantlab.vault import encrypt_document

    ciphertext = encrypt_document(
        b'{"unknown":{"api_key":"fake"}}',
        settings.vault_key,
    )
    monkeypatch.setattr(
        "quantlab.vault_store._request",
        lambda *_args, **_kwargs: [{"ciphertext": ciphertext}],
    )
    with pytest.raises(VaultStorageError, match="failed validation"):
        _load(settings)


def test_load_rejects_tampered_ciphertext_without_leaking_crypto_error(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        "quantlab.vault_store._request",
        lambda *_args, **_kwargs: [{"ciphertext": "not-valid-fernet-ciphertext"}],
    )
    with pytest.raises(VaultStorageError, match="invalid or unauthenticated"):
        _load(_settings())
