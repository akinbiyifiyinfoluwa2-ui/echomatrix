"""Health, readiness, and system endpoint contract tests."""

from fastapi.testclient import TestClient

from quantlab.config import Settings
from quantlab.main import app

client = TestClient(app)


def test_health_check_returns_service_status() -> None:
    response = client.get("/healthz")
    assert response.status_code == 200
    assert response.json() == {
        "status": "ok",
        "service": "quantlab-api",
        "version": "0.1.0",
    }


def test_readiness_fails_closed_when_database_is_unavailable(monkeypatch) -> None:
    async def unavailable(_settings: Settings) -> bool:
        return False

    monkeypatch.setattr("quantlab.main.probe_database", unavailable)
    response = client.get("/readyz")
    assert response.status_code == 503
    assert response.json() == {"status": "not_ready", "dependency": "supabase"}


def test_readiness_succeeds_when_database_probe_passes(monkeypatch) -> None:
    async def available(_settings: Settings) -> bool:
        return True

    monkeypatch.setattr("quantlab.main.probe_database", available)
    response = client.get("/readyz")
    assert response.status_code == 200
    assert response.json() == {"status": "ready", "dependency": "supabase"}


def test_system_endpoint_exposes_safe_metadata_only() -> None:
    response = client.get("/api/v1/system")
    assert response.status_code == 200
    body = response.json()
    assert body["service"] == "quantlab-api"
    assert body["version"] == "0.1.0"
    assert body["environment"] == "development"
    assert "secret_key" not in body


def test_openapi_schema_is_available() -> None:
    response = client.get("/openapi.json")
    assert response.status_code == 200
    schema = response.json()
    assert schema["info"]["title"] == "QuantLab API"
    assert "/healthz" in schema["paths"]
    assert "/readyz" in schema["paths"]
    assert "/api/v1/system" in schema["paths"]
