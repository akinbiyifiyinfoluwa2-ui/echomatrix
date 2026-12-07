"""Protected write-only provider credential API tests."""

from unittest.mock import AsyncMock

from fastapi.testclient import TestClient

from quantlab.main import app
from quantlab.vault_store import VaultStorageError

client = TestClient(app)


def _auth(monkeypatch):
    monkeypatch.setenv("QUANTLAB_ADMIN_TOKEN", "admin-test-token")
    return {"Authorization": "Bearer admin-test-token"}


def test_credential_status_returns_metadata_only(monkeypatch) -> None:
    headers = _auth(monkeypatch)
    monkeypatch.setattr(
        "quantlab.main.load_credentials",
        AsyncMock(return_value={"gemini": {"api_key": "must-never-be-returned"}}),
    )
    response = client.get("/api/v1/admin/credentials", headers=headers)
    assert response.status_code == 200
    assert response.json() == {
        "providers": [{"id": "gemini", "configured": True}]
    }
    assert "must-never-be-returned" not in response.text


def test_save_provider_credentials_is_write_only(monkeypatch, caplog) -> None:
    headers = _auth(monkeypatch)
    saved = {}
    monkeypatch.setattr("quantlab.main.load_credentials", AsyncMock(return_value={}))
    monkeypatch.setattr(
        "quantlab.main.save_credentials",
        AsyncMock(side_effect=lambda _settings, document: saved.update(document)),
    )
    secret = "fake-gemini-secret-value"
    response = client.put(
        "/api/v1/admin/credentials/gemini",
        headers=headers,
        json={"credentials": {"api_key": secret}},
    )
    assert response.status_code == 200
    assert response.json() == {"provider": "gemini", "saved": True}
    assert saved == {"gemini": {"api_key": secret}}
    assert secret not in response.text
    assert secret not in caplog.text


def test_save_provider_credentials_rejects_invalid_fields(monkeypatch) -> None:
    headers = _auth(monkeypatch)
    monkeypatch.setattr("quantlab.main.load_credentials", AsyncMock(return_value={}))
    response = client.put(
        "/api/v1/admin/credentials/gemini",
        headers=headers,
        json={"credentials": {"wrong_field": "fake"}},
    )
    assert response.status_code == 422
    assert "fake" not in response.text


def test_save_provider_credentials_rejects_unknown_provider(monkeypatch) -> None:
    headers = _auth(monkeypatch)
    response = client.put(
        "/api/v1/admin/credentials/unknown",
        headers=headers,
        json={"credentials": {"api_key": "fake"}},
    )
    assert response.status_code == 404


def test_remove_provider_credentials_updates_document(monkeypatch) -> None:
    headers = _auth(monkeypatch)
    saved = {}
    monkeypatch.setattr(
        "quantlab.main.load_credentials",
        AsyncMock(
            return_value={
                "gemini": {"api_key": "fake"},
                "nvidia": {"api_key": "fake2"},
            }
        ),
    )
    monkeypatch.setattr(
        "quantlab.main.save_credentials",
        AsyncMock(side_effect=lambda _settings, document: saved.update(document)),
    )
    response = client.delete("/api/v1/admin/credentials/gemini", headers=headers)
    assert response.status_code == 200
    assert response.json() == {"provider": "gemini", "deleted": True}
    assert saved == {"nvidia": {"api_key": "fake2"}}


def test_remove_last_provider_deletes_vault_document(monkeypatch) -> None:
    headers = _auth(monkeypatch)
    deleted = []
    monkeypatch.setattr(
        "quantlab.main.load_credentials",
        AsyncMock(return_value={"gemini": {"api_key": "fake"}}),
    )
    monkeypatch.setattr(
        "quantlab.main.delete_credentials",
        AsyncMock(side_effect=lambda _settings: deleted.append(True)),
    )
    response = client.delete("/api/v1/admin/credentials/gemini", headers=headers)
    assert response.status_code == 200
    assert response.json() == {"provider": "gemini", "deleted": True}
    assert deleted == [True]


def test_credential_status_fails_closed_when_storage_is_unavailable(monkeypatch) -> None:
    headers = _auth(monkeypatch)

    def unavailable(_settings):
        raise VaultStorageError("internal detail must not leak")

    monkeypatch.setattr("quantlab.main.load_credentials", AsyncMock(side_effect=unavailable))
    response = client.get("/api/v1/admin/credentials", headers=headers)
    assert response.status_code == 503
    assert response.json()["detail"] == "Credential storage is unavailable"
    assert "internal detail" not in response.text


def test_credential_write_rejects_unauthenticated_request() -> None:
    response = client.put(
        "/api/v1/admin/credentials/gemini",
        json={"credentials": {"api_key": "fake"}},
    )
    assert response.status_code == 401


def test_cookie_credential_write_requires_csrf_token(monkeypatch) -> None:
    monkeypatch.setenv("QUANTLAB_ADMIN_TOKEN", "admin-test-token")
    from quantlab.main import app

    browser = TestClient(app)
    login = browser.post(
        "/api/v1/admin/login",
        headers={"Origin": "http://testserver"},
        json={"password": "admin-test-token"},
    )
    assert login.status_code == 200
    response = browser.put(
        "/api/v1/admin/credentials/gemini",
        json={"credentials": {"api_key": "fake"}},
    )
    assert response.status_code == 403
