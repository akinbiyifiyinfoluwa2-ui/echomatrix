"""HTTP application entry point for QuantLab."""

from secrets import compare_digest, token_urlsafe

from fastapi import Depends, FastAPI, HTTPException, Request, Response, status
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from quantlab import __version__
from quantlab.auth import CSRF_COOKIE, SESSION_COOKIE, require_admin
from quantlab.browser_session import issue_session
from quantlab.config import get_settings
from quantlab.database import probe_database
from quantlab.login_throttle import clear_login_failures, login_allowed, record_login_failure
from quantlab.providers import list_providers

settings = get_settings()

app = FastAPI(
    title="QuantLab API",
    version=__version__,
    description="Read-only financial research and analytics API.",
)


class AdminLogin(BaseModel):
    """Administrator password submitted over HTTPS."""

    password: str = Field(min_length=1, max_length=1024)


def _secure_cookie() -> bool:
    return get_settings().environment == "production"


@app.get("/healthz", tags=["operations"])
async def health_check() -> dict[str, str]:
    """Report that the API process is responding."""
    return {
        "status": "ok",
        "service": "quantlab-api",
        "version": __version__,
    }


@app.get("/readyz", tags=["operations"])
async def readiness_check() -> JSONResponse:
    """Report readiness only when the configured database can be reached."""
    if not await probe_database(settings):
        return JSONResponse(
            status_code=503,
            content={"status": "not_ready", "dependency": "supabase"},
        )
    return JSONResponse(
        status_code=200,
        content={"status": "ready", "dependency": "supabase"},
    )


@app.get("/api/v1/system", tags=["system"])
async def system_info() -> dict[str, str]:
    """Expose non-sensitive service metadata only."""
    return {
        "service": "quantlab-api",
        "version": __version__,
        "environment": settings.environment,
        "database_configured": str(settings.supabase_configured).lower(),
    }


@app.post("/api/v1/admin/login", tags=["administration"])
async def admin_login(
    payload: AdminLogin, request: Request, response: Response
) -> dict[str, bool | str]:
    """Exchange the administrator password for an HttpOnly browser session."""
    expected_origin = str(request.base_url).rstrip("/")
    supplied_origin = request.headers.get("origin", "").rstrip("/")
    admin_password = get_settings().admin_token
    if supplied_origin != expected_origin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Invalid request origin",
        )
    client_key = request.client.host if request.client else "unknown"
    if not login_allowed(client_key):
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Too many failed login attempts; try again later",
            headers={"Retry-After": "900"},
        )
    if not admin_password or not compare_digest(payload.password, admin_password):
        record_login_failure(client_key)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid administrator credentials",
        )

    clear_login_failures(client_key)
    csrf_token = token_urlsafe(32)
    response.set_cookie(
        SESSION_COOKIE,
        issue_session(admin_password),
        max_age=8 * 60 * 60,
        httponly=True,
        secure=_secure_cookie(),
        samesite="strict",
        path="/",
    )
    response.set_cookie(
        CSRF_COOKIE,
        csrf_token,
        max_age=8 * 60 * 60,
        httponly=False,
        secure=_secure_cookie(),
        samesite="strict",
        path="/",
    )
    return {"authenticated": True, "csrf_token": csrf_token}


@app.post("/api/v1/admin/logout", tags=["administration"])
async def admin_logout(
    response: Response,
    _: None = Depends(require_admin),
) -> dict[str, bool]:
    """End the current browser session."""
    response.delete_cookie(
        SESSION_COOKIE, path="/", secure=_secure_cookie(), httponly=True, samesite="strict"
    )
    response.delete_cookie(
        CSRF_COOKIE, path="/", secure=_secure_cookie(), httponly=False, samesite="strict"
    )
    return {"authenticated": False}


@app.get("/api/v1/admin/session", tags=["administration"])
async def admin_session(
    request: Request,
    _: None = Depends(require_admin),
) -> dict[str, bool | str]:
    """Confirm administrator access and return the CSRF token for browser sessions."""
    csrf_token = request.cookies.get(CSRF_COOKIE)
    if csrf_token:
        return {"authenticated": True, "csrf_token": csrf_token}
    return {"authenticated": True}


@app.get("/api/v1/integrations/catalog", tags=["integrations"])
async def integration_catalog() -> dict[str, list[dict[str, object]]]:
    """List supported providers and credential form metadata, never credentials."""
    return {"providers": list_providers()}
