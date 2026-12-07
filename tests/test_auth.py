"""Administration authentication endpoint tests."""

from fastapi.testclient import TestClient

from quantlab.main import app

client = TestClient(app)


def test_admin_session_rejects_missing_token(monkeypatch) -> None:
    monkeypatch.delenv("QUANTLAB_ADMIN_TOKEN", raising=False)
    response = client.get("/api/v1/admin/session")
    assert response.status_code == 401


def test_admin_session_rejects_wrong_token(monkeypatch) -> None:
    monkeypatch.setenv("QUANTLAB_ADMIN_TOKEN", "correct-test-token")
    response = client.get(
        "/api/v1/admin/session",
        headers={"Authorization": "Bearer wrong-token"},
    )
    assert response.status_code == 401


def test_admin_session_accepts_configured_token(monkeypatch) -> None:
    monkeypatch.setenv("QUANTLAB_ADMIN_TOKEN", "correct-test-token")
    response = client.get(
        "/api/v1/admin/session",
        headers={"Authorization": "Bearer correct-test-token"},
    )
    assert response.status_code == 200
    assert response.json() == {"authenticated": True}
