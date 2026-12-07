"""Administration bearer and browser-session authentication tests."""

from fastapi.testclient import TestClient

from quantlab.browser_session import issue_session, verify_session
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


def test_browser_login_rejects_wrong_password(monkeypatch) -> None:
    monkeypatch.setenv("QUANTLAB_ADMIN_TOKEN", "correct-test-token")
    browser = TestClient(app)
    response = browser.post(
        "/api/v1/admin/login",
        headers={"Origin": "http://testserver"},
        json={"password": "wrong"},
    )
    assert response.status_code == 401
    assert "quantlab_session" not in browser.cookies


def test_browser_login_rejects_cross_origin_request(monkeypatch) -> None:
    monkeypatch.setenv("QUANTLAB_ADMIN_TOKEN", "correct-test-token")
    browser = TestClient(app)
    response = browser.post(
        "/api/v1/admin/login",
        headers={"Origin": "https://attacker.example"},
        json={"password": "correct-test-token"},
    )
    assert response.status_code == 403
    assert "quantlab_session" not in browser.cookies


def test_browser_login_sets_http_only_session_and_csrf_token(monkeypatch) -> None:
    monkeypatch.setenv("QUANTLAB_ADMIN_TOKEN", "correct-test-token")
    browser = TestClient(app)
    response = browser.post(
        "/api/v1/admin/login",
        headers={"Origin": "http://testserver"},
        json={"password": "correct-test-token"},
    )
    assert response.status_code == 200
    assert response.json()["authenticated"] is True
    assert "csrf_token" in response.json()
    assert "httponly" in response.headers["set-cookie"].lower()
    session = browser.get("/api/v1/admin/session")
    assert session.status_code == 200
    assert session.json()["csrf_token"] == response.json()["csrf_token"]


def test_browser_logout_requires_csrf_token(monkeypatch) -> None:
    monkeypatch.setenv("QUANTLAB_ADMIN_TOKEN", "correct-test-token")
    browser = TestClient(app)
    login = browser.post(
        "/api/v1/admin/login",
        headers={"Origin": "http://testserver"},
        json={"password": "correct-test-token"},
    )
    assert login.status_code == 200
    response = browser.post("/api/v1/admin/logout")
    assert response.status_code == 403


def test_browser_logout_clears_session_with_csrf_token(monkeypatch) -> None:
    monkeypatch.setenv("QUANTLAB_ADMIN_TOKEN", "correct-test-token")
    browser = TestClient(app)
    login = browser.post(
        "/api/v1/admin/login",
        headers={"Origin": "http://testserver"},
        json={"password": "correct-test-token"},
    )
    csrf = login.json()["csrf_token"]
    response = browser.post(
        "/api/v1/admin/logout",
        headers={"X-CSRF-Token": csrf},
    )
    assert response.status_code == 200
    assert browser.get("/api/v1/admin/session").status_code == 401


def test_signed_session_rejects_tampering_and_expiry() -> None:
    token = issue_session("test-secret", now=100)
    assert verify_session(token, "test-secret", now=101)
    assert not verify_session(token + "x", "test-secret", now=101)
    assert not verify_session(token, "wrong-secret", now=101)
    assert not verify_session(token, "test-secret", now=100 + 8 * 60 * 60)
