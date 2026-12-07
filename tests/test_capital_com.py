"""Capital.com read-only connection verification tests."""

import asyncio

import httpx

from quantlab.capital_com import CapitalComConnectionError
from quantlab.capital_com import test_connection as verify_connection


class FakeResponse:
    def __init__(self, status_code=200, headers=None, data=None):
        self.status_code = status_code
        self.headers = headers or {}
        self._data = data if data is not None else {"markets": []}

    def raise_for_status(self):
        if self.status_code >= 400:
            request = httpx.Request("GET", "https://unit.test")
            response = httpx.Response(self.status_code, request=request)
            raise httpx.HTTPStatusError("failure", request=request, response=response)

    def json(self):
        return self._data


class FakeClient:
    calls = []

    def __init__(self, *args, **kwargs):
        self.base_url = kwargs.get("base_url")

    async def __aenter__(self):
        return self

    async def __aexit__(self, *args):
        return False

    async def post(self, path, **kwargs):
        self.calls.append(("POST", path, kwargs))
        return FakeResponse(headers={"CST": "fake-cst", "X-SECURITY-TOKEN": "fake-token"})

    async def get(self, path, **kwargs):
        self.calls.append(("GET", path, kwargs))
        return FakeResponse(data={"markets": []})

    async def delete(self, path, **kwargs):
        self.calls.append(("DELETE", path, kwargs))
        return FakeResponse()


def test_capital_com_connection_uses_demo_read_only_calls(monkeypatch):
    FakeClient.calls = []
    monkeypatch.setattr("quantlab.capital_com.httpx.AsyncClient", FakeClient)
    result = asyncio.run(verify_connection(
        {"api_key": "fake-api-key", "identifier": "fake-user", "password": "fake-password"}
    ))
    assert result == {
        "status": "connected",
        "environment": "demo",
        "market_data_check": "passed",
    }
    methods = [(method, path) for method, path, _ in FakeClient.calls]
    assert methods == [
        ("POST", "/api/v1/session"),
        ("GET", "/api/v1/markets"),
        ("DELETE", "/api/v1/session"),
    ]
    assert all(path not in {"/api/v1/positions", "/api/v1/workingorders"} for _, path in methods)
    login = FakeClient.calls[0][2]
    assert login["headers"]["X-CAP-API-KEY"] == "fake-api-key"
    assert login["json"]["encryptedPassword"] is False


def test_capital_com_rejects_missing_credentials():
    try:
        asyncio.run(verify_connection({"api_key": "fake"}))
    except CapitalComConnectionError as exc:
        assert str(exc) == "credentials_invalid"
    else:
        raise AssertionError("invalid credentials were accepted")


def test_capital_com_maps_authentication_failure(monkeypatch):
    class UnauthorizedClient(FakeClient):
        async def post(self, path, **kwargs):
            return FakeResponse(status_code=401)

    monkeypatch.setattr("quantlab.capital_com.httpx.AsyncClient", UnauthorizedClient)
    try:
        asyncio.run(
            verify_connection(
                {"api_key": "fake-api-key", "identifier": "fake-user", "password": "fake-password"}
            )
        )
    except CapitalComConnectionError as exc:
        assert str(exc) == "authentication_failed"
    else:
        raise AssertionError("unauthorized credentials were accepted")
