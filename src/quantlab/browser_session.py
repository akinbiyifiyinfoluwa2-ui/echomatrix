"""Signed, short-lived browser sessions for the single-administrator dashboard."""

import base64
import hashlib
import hmac
import time

SESSION_TTL_SECONDS = 8 * 60 * 60


def issue_session(secret: str, *, now: int | None = None) -> str:
    """Create a tamper-evident session token with an eight-hour expiry."""
    expires = (int(time.time()) if now is None else now) + SESSION_TTL_SECONDS
    payload = str(expires)
    signature = hmac.new(secret.encode(), payload.encode(), hashlib.sha256).digest()
    encoded = base64.urlsafe_b64encode(signature).decode().rstrip("=")
    return f"{payload}.{encoded}"


def verify_session(token: str | None, secret: str, *, now: int | None = None) -> bool:
    """Validate signature and expiry without leaking comparison information."""
    if not token or not secret:
        return False
    try:
        payload, supplied = token.split(".", 1)
        expires = int(payload)
    except (ValueError, TypeError):
        return False
    current = int(time.time()) if now is None else now
    if expires <= current:
        return False
    expected = issue_signature(secret, payload)
    return hmac.compare_digest(supplied, expected)


def issue_signature(secret: str, payload: str) -> str:
    signature = hmac.new(secret.encode(), payload.encode(), hashlib.sha256).digest()
    return base64.urlsafe_b64encode(signature).decode().rstrip("=")
