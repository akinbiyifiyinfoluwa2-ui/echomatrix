"""Dashboard integration catalog contract tests."""

from fastapi.testclient import TestClient

from quantlab.main import app

client = TestClient(app)


def test_catalog_lists_expected_provider_integrations() -> None:
    response = client.get("/api/v1/integrations/catalog")
    assert response.status_code == 200
    providers = response.json()["providers"]
    provider_ids = {provider["id"] for provider in providers}
    assert {
        "supabase",
        "capital_com",
        "gemini",
        "nvidia",
        "tickerlayer",
        "twelvedata",
        "massive",
        "firecrawl",
    } <= provider_ids


def test_catalog_defines_masked_secret_fields_and_read_only_broker_mode() -> None:
    providers = {
        provider["id"]: provider
        for provider in client.get("/api/v1/integrations/catalog").json()["providers"]
    }
    capital = providers["capital_com"]
    assert capital["access_mode"] == (
        "read-only in QuantLab; order execution disabled"
    )
    assert {field["name"] for field in capital["fields"]} == {
        "api_key",
        "identifier",
        "password",
    }
    assert all(
        field["input_type"] == "password"
        for field in capital["fields"]
        if field["name"] != "identifier"
    )


def test_catalog_never_contains_credential_values() -> None:
    body = client.get("/api/v1/integrations/catalog").text
    assert "secret_key_value" not in body
    assert "api_key_value" not in body
    assert "password_value" not in body
