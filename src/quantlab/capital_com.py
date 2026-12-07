"""Read-only Capital.com connectivity verification.

The integration uses the demo API host by default. It authenticates, performs
one market-search GET request, and closes the temporary session. No dealing
or account-modification endpoints are called.
"""

from typing import Any

import httpx

_BASE_URL = "https://demo-api-capital.backend-capital.com"
_TIMEOUT = httpx.Timeout(12.0, connect=5.0)


class CapitalComConnectionError(RuntimeError):
    """Raised when Capital.com authentication or market-data checks fail."""


async def test_connection(credentials: dict[str, str]) -> dict[str, str]:
    """Verify credentials and a read-only market-data request against demo."""
    required = {"api_key", "identifier", "password"}
    if set(credentials) != required or any(not value.strip() for value in credentials.values()):
        raise CapitalComConnectionError("credentials_invalid")

    headers = {"X-CAP-API-KEY": credentials["api_key"]}
    session_headers: dict[str, str] = {}
    authenticated = False

    try:
        async with httpx.AsyncClient(
            base_url=_BASE_URL,
            timeout=_TIMEOUT,
            follow_redirects=False,
        ) as client:
            response = await client.post(
                "/api/v1/session",
                headers=headers,
                json={
                    "identifier": credentials["identifier"],
                    "password": credentials["password"],
                    "encryptedPassword": False,
                },
            )
            if response.status_code in (401, 403):
                raise CapitalComConnectionError("authentication_failed")
            if response.status_code == 429:
                raise CapitalComConnectionError("rate_limited")
            response.raise_for_status()
            session_headers = {
                name: response.headers[name]
                for name in ("CST", "X-SECURITY-TOKEN")
                if name in response.headers
            }
            if set(session_headers) != {"CST", "X-SECURITY-TOKEN"}:
                raise CapitalComConnectionError("session_tokens_missing")
            authenticated = True

            market_response = await client.get(
                "/api/v1/markets",
                params={"searchTerm": "Gold"},
                headers=session_headers,
            )
            if market_response.status_code in (401, 403):
                raise CapitalComConnectionError("market_data_unauthorized")
            market_response.raise_for_status()
            data: Any = market_response.json()
            if not isinstance(data, dict):
                raise CapitalComConnectionError("market_data_response_invalid")
            return {
                "status": "connected",
                "environment": "demo",
                "market_data_check": "passed",
            }
    except CapitalComConnectionError:
        raise
    except httpx.HTTPStatusError as exc:
        if exc.response.status_code == 429:
            raise CapitalComConnectionError("rate_limited") from exc
        raise CapitalComConnectionError("provider_rejected_request") from exc
    except (httpx.HTTPError, ValueError) as exc:
        raise CapitalComConnectionError("provider_unreachable") from exc
    finally:
        if authenticated and session_headers:
            try:
                async with httpx.AsyncClient(
                    base_url=_BASE_URL,
                    timeout=_TIMEOUT,
                    follow_redirects=False,
                ) as client:
                    await client.delete("/api/v1/session", headers=session_headers)
            except httpx.HTTPError:
                pass
