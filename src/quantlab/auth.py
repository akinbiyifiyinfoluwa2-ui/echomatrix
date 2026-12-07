"""Authentication dependencies for API clients and browser dashboard sessions."""

from secrets import compare_digest
from typing import Annotated

from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from quantlab.browser_session import verify_session
from quantlab.config import get_settings

_bearer = HTTPBearer(auto_error=False)
SESSION_COOKIE = "quantlab_session"
CSRF_COOKIE = "quantlab_csrf"
_SAFE_METHODS = {"GET", "HEAD", "OPTIONS"}


async def require_admin(
    request: Request,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer)] = None,
) -> None:
    """Authorize bearer clients or signed browser sessions; enforce CSRF for cookie writes."""
    settings = get_settings()
    expected = settings.admin_token
    supplied = credentials.credentials if credentials else None
    if expected and supplied and compare_digest(supplied, expected):
        return

    session_token = request.cookies.get(SESSION_COOKIE)
    if not expected or not verify_session(session_token, expected):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Administrator authentication required",
            headers={"WWW-Authenticate": "Bearer"},
        )

    if request.method.upper() not in _SAFE_METHODS:
        csrf_cookie = request.cookies.get(CSRF_COOKIE)
        csrf_header = request.headers.get("X-CSRF-Token")
        if not csrf_cookie or not csrf_header or not compare_digest(csrf_cookie, csrf_header):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="CSRF validation failed",
            )
