"""Server-only encrypted provider credential storage in Supabase.

This module deliberately exposes no HTTP routes. Callers must enforce admin
authorization before invoking these functions. Plaintext is encrypted before
leaving the process and is never returned by an API endpoint.
"""

import asyncio
import json
import urllib.error
import urllib.request
from datetime import UTC, datetime
from typing import Any

from quantlab.config import Settings
from quantlab.providers import PROVIDERS
from quantlab.vault import VaultConfigurationError, decrypt_document, encrypt_document

_VAULT_ROW_ID = "provider_credentials"


class VaultStorageError(RuntimeError):
    """Raised when encrypted credential storage cannot be completed."""


def _headers(settings: Settings, *, prefer: str | None = None) -> dict[str, str]:
    if not settings.supabase_configured:
        raise VaultStorageError("Supabase storage is not configured")
    headers = {
        "apikey": settings.supabase_secret_key or "",
        "Authorization": f"Bearer {settings.supabase_secret_key}",
        "Accept": "application/json",
        "Content-Type": "application/json",
    }
    if prefer:
        headers["Prefer"] = prefer
    return headers


def _request(
    settings: Settings,
    method: str,
    path: str,
    body: dict[str, Any] | None = None,
    *,
    prefer: str | None = None,
) -> Any:
    payload = json.dumps(body).encode("utf-8") if body is not None else None
    request = urllib.request.Request(
        f"{settings.supabase_url}/rest/v1/{path}",
        data=payload,
        headers=_headers(settings, prefer=prefer),
        method=method,
    )
    try:
        with urllib.request.urlopen(request, timeout=10) as response:
            raw = response.read()
            return json.loads(raw) if raw else None
    except (urllib.error.HTTPError, urllib.error.URLError, TimeoutError, OSError) as exc:
        raise VaultStorageError("Encrypted credential storage request failed") from exc


def _validate_credentials(credentials: dict[str, dict[str, str]]) -> None:
    """Reject unknown providers, missing fields, blank values, and unexpected fields."""
    if not isinstance(credentials, dict):
        raise ValueError("Credential document must be an object")
    provider_fields = {
        provider["id"]: {field["name"] for field in provider["fields"]}
        for provider in PROVIDERS
    }
    for provider_id, values in credentials.items():
        allowed = provider_fields.get(provider_id)
        if allowed is None or not isinstance(values, dict):
            raise ValueError("Unknown provider or invalid credential object")
        if set(values) != allowed or any(
            not isinstance(value, str) or not value.strip() for value in values.values()
        ):
            raise ValueError("Credential fields are incomplete or invalid")


def _save(settings: Settings, credentials: dict[str, dict[str, str]]) -> None:
    _validate_credentials(credentials)
    if not settings.supabase_configured:
        raise VaultStorageError("Supabase storage is not configured")
    if not settings.vault_key:
        raise VaultConfigurationError("QUANTLAB_VAULT_KEY is not configured")
    plaintext = json.dumps(credentials, separators=(",", ":"), sort_keys=True).encode()
    ciphertext = encrypt_document(plaintext, settings.vault_key)
    _request(
        settings,
        "POST",
        "quantlab_secret_vault?on_conflict=id",
        {
            "id": _VAULT_ROW_ID,
            "ciphertext": ciphertext,
            "updated_at": datetime.now(UTC).isoformat(),
        },
        prefer="resolution=merge-duplicates,return=minimal",
    )


def _load(settings: Settings) -> dict[str, dict[str, str]]:
    if not settings.supabase_configured:
        raise VaultStorageError("Supabase storage is not configured")
    if not settings.vault_key:
        raise VaultConfigurationError("QUANTLAB_VAULT_KEY is not configured")
    rows = _request(
        settings,
        "GET",
        f"quantlab_secret_vault?id=eq.{_VAULT_ROW_ID}&select=ciphertext&limit=1",
    )
    if not isinstance(rows, list) or not rows:
        return {}
    ciphertext = rows[0].get("ciphertext")
    if not isinstance(ciphertext, str):
        raise VaultStorageError("Stored credential document is malformed")
    try:
        document = json.loads(decrypt_document(ciphertext, settings.vault_key))
    except (
        VaultConfigurationError,
        UnicodeDecodeError,
        json.JSONDecodeError,
        AttributeError,
    ) as exc:
        raise VaultStorageError("Stored credential document is invalid or unauthenticated") from exc
    if not isinstance(document, dict):
        raise VaultStorageError("Stored credential document must be an object")
    try:
        _validate_credentials(document)
    except ValueError as exc:
        raise VaultStorageError("Stored credential document failed validation") from exc
    return document


def _delete(settings: Settings) -> None:
    _request(settings, "DELETE", f"quantlab_secret_vault?id=eq.{_VAULT_ROW_ID}")


async def save_credentials(
    settings: Settings, credentials: dict[str, dict[str, str]]
) -> None:
    """Encrypt and persist the complete provider credential document."""
    await asyncio.to_thread(_save, settings, credentials)


async def load_credentials(settings: Settings) -> dict[str, dict[str, str]]:
    """Load and decrypt the server-only provider credential document."""
    return await asyncio.to_thread(_load, settings)


async def delete_credentials(settings: Settings) -> None:
    """Delete the encrypted provider credential document."""
    await asyncio.to_thread(_delete, settings)
