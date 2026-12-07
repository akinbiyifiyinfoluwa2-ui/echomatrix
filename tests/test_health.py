"""Health endpoint contract tests."""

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


def test_openapi_schema_is_available() -> None:
    response = client.get("/openapi.json")

    assert response.status_code == 200
    schema = response.json()
    assert schema["info"]["title"] == "QuantLab API"
    assert "/healthz" in schema["paths"]
