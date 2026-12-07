"""Health and system endpoint contract tests."""

from fastapi.testclient import TestClient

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


def test_readiness_endpoint_is_available() -> None:
    response = client.get("/readyz")

    assert response.status_code == 200
    assert response.json() == {"status": "ready"}


def test_versioned_system_endpoint_exposes_safe_metadata() -> None:
    response = client.get("/api/v1/system")

    assert response.status_code == 200
    assert response.json() == {
        "service": "quantlab-api",
        "version": "0.1.0",
        "environment": "development",
    }


def test_openapi_schema_is_available() -> None:
    response = client.get("/openapi.json")

    assert response.status_code == 200
    schema = response.json()
    assert schema["info"]["title"] == "QuantLab API"
    assert "/healthz" in schema["paths"]
    assert "/readyz" in schema["paths"]
    assert "/api/v1/system" in schema["paths"]
