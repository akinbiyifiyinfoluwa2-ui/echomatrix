"""Browser dashboard delivery tests."""

# ruff: noqa: I001

from fastapi.testclient import TestClient

from quantlab.main import app


client = TestClient(app)


def test_dashboard_is_served_without_external_assets() -> None:
    response = client.get("/")
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/html")
    assert "QuantLab" in response.text
    assert "/api/v1/admin/login" in response.text
    assert "/api/v1/admin/credentials/" in response.text
    assert "Test demo connection" in response.text
    assert "/api/v1/admin/integrations/" in response.text
    assert "https://" not in response.text
    assert "localStorage" not in response.text
    assert "sessionStorage" not in response.text
    assert response.headers["x-content-type-options"] == "nosniff"
    assert response.headers["x-frame-options"] == "DENY"
    assert "frame-ancestors 'none'" in response.headers["content-security-policy"]
