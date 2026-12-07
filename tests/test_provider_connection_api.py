"""Protected provider connection-test route tests."""

from unittest.mock import AsyncMock

from fastapi.testclient import TestClient

from quantlab.main import app

client = TestClient(app)


def _auth(monkeypatch):
    monkeypatch.setenv("QUANTLAB_ADMIN_TOKEN", "admin-test-token")
    return {"Authorization": "Bearer admin-test-token"}


def test_capital_com_connection_test_returns_safe_result(monkeypatch):
    headers = _auth(monkeypatch)
    monkeypatch.setattr(
        "quantlab.main.load_credentials",
        AsyncMock(
            return_value={
                "capital_com": {
                    "api_key": "fake-api-key",
                    "identifier": "fake-user",
                    "password": "fake-password",
                }
            }
        ),
    )
    monkeypatch.setattr(
        "quantlab.main.test_capital_com",
        AsyncMock(
            return_value={
                "status": "connected",
                "environment": "demo",
                "market_data_check": "passed",
            }
        ),
    )
    response = client.post("/api/v1/admin/integrations/capital_com/test", headers=headers)
    assert response.status_code == 200
    assert response.json() == {
        "status": "connected",
        "environment": "demo",
        "market_data_check": "passed",
    }
    assert "fake-api-key" not in response.text
    assert "fake-password" not in response.text


def test_provider_connection_test_rejects_unauthenticated_request():
    response = client.post("/api/v1/admin/integrations/capital_com/test")
    assert response.status_code == 401


def test_provider_connection_test_rejects_unsupported_provider(monkeypatch):
    response = client.post(
        "/api/v1/admin/integrations/gemini/test",
        headers=_auth(monkeypatch),
    )
    assert response.status_code == 501


def test_provider_connection_test_requires_saved_credentials(monkeypatch):
    monkeypatch.setattr(
        "quantlab.main.load_credentials",
        AsyncMock(return_value={}),
    )
    response = client.post(
        "/api/v1/admin/integrations/capital_com/test",
        headers=_auth(monkeypatch),
    )
    assert response.status_code == 409
