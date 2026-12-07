"""Server-side Supabase connectivity probe tests."""

import urllib.error
from http.client import HTTPMessage

from quantlab.config import Settings
from quantlab.database import _probe


class FakeResponse:
    status = 200

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return False


def configured_settings() -> Settings:
    return Settings(
        environment="test",
        log_level="INFO",
        supabase_url="https://project-ref.supabase.co",
        supabase_secret_key="sb_secret_test_only",
    )


def test_probe_uses_existing_quantlab_table_and_server_side_key(monkeypatch) -> None:
    captured = {}

    def fake_urlopen(request, timeout):
        captured["url"] = request.full_url
        captured["apikey"] = request.get_header("Apikey")
        captured["authorization"] = request.get_header("Authorization")
        captured["timeout"] = timeout
        return FakeResponse()

    monkeypatch.setattr("quantlab.database.urllib.request.urlopen", fake_urlopen)

    assert _probe(configured_settings()) is True
    assert captured["url"] == (
        "https://project-ref.supabase.co/rest/v1/ql_datasets?select=id&limit=1"
    )
    assert captured["apikey"] == "sb_secret_test_only"
    assert captured["authorization"] == "Bearer sb_secret_test_only"
    assert captured["timeout"] == 5


def test_probe_fails_closed_without_supabase_configuration() -> None:
    settings = Settings(environment="test", log_level="INFO")
    assert _probe(settings) is False


def test_probe_returns_false_for_permission_or_network_errors(monkeypatch) -> None:
    def forbidden(_request, timeout):
        raise urllib.error.HTTPError(
            "https://project-ref.supabase.co/rest/v1/ql_datasets",
            403,
            "Forbidden",
            HTTPMessage(),
            None,
        )

    monkeypatch.setattr("quantlab.database.urllib.request.urlopen", forbidden)
    assert _probe(configured_settings()) is False
