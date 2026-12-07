"""Constant-time bearer-token authentication for private administration routes."""

from secrets import compare_digest

from fastapi import HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from quantlab.config import get_settings

_bearer = HTTPBearer(auto_error=False)


async def require_admin(
    credentials: HTTPAuthorizationCredentials | None = None,
) -> None:
    """Reject requests unless they present the configured server-side admin token."""
    settings = get_settings()
    expected = settings.admin_token
    supplied = credentials.credentials if credentials else None
    if not expected or not supplied or not compare_digest(supplied, expected):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Administrator authentication required",
            headers={"WWW-Authenticate": "Bearer"},
        )
