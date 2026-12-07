"""HTTP application entry point for QuantLab."""

from logging import getLogger
from pathlib import Path
from secrets import compare_digest, token_urlsafe

from fastapi import Depends, FastAPI, HTTPException, Request, Response, status
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel, Field

from quantlab import __version__
from quantlab.auth import CSRF_COOKIE, SESSION_COOKIE, require_admin
from quantlab.browser_session import issue_session
from quantlab.capital_com import CapitalComConnectionError
from quantlab.capital_com import test_connection as test_capital_com
from quantlab.config import get_settings
from quantlab.database import probe_database
from quantlab.login_throttle import clear_login_failures, login_allowed, record_login_failure
from quantlab.providers import PROVIDERS, list_providers
from quantlab.vault import VaultConfigurationError
from quantlab.vault_store import (
    VaultStorageError,
    delete_credentials,
    load_credentials,
    save_credentials,
)

settings = get_settings()
logger = getLogger("quantlab.audit")
_PROVIDER_IDS = {provider["id"] for provider in PROVIDERS}

app = FastAPI(
    title="QuantLab API",
    version=__version__,
    description="Read-only financial research and analytics API.",
)


@app.get("/", include_in_schema=False)
async def dashboard() -> FileResponse:
    """Serve the self-contained, mobile-friendly administration dashboard."""
    dashboard_file = Path(__file__).resolve().parent / "static" / "index.html"
    return FileResponse(dashboard_file, media_type="text/html")


@app.middleware("http")
async def add_security_headers(request: Request, call_next):
    """Apply baseline browser security headers to dashboard and API responses."""
    response = await call_next(request)
    response.headers["Content-Security-Policy"] = (
        "default-src 'self'; script-src 'self' 'unsafe-inline'; "
        "style-src 'self' 'unsafe-inline'; connect-src 'self'; "
        "img-src 'self' data:; object-src 'none'; base-uri 'self'; "
        "form-action 'self'; frame-ancestors 'none'"
    )
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    return response


class AdminLogin(BaseModel):
    """Administrator password submitted over HTTPS."""

    password: str = Field(min_length=1, max_length=1024)


class CredentialSubmission(BaseModel):
    """Provider credential fields submitted over an authenticated session."""

    credentials: dict[str, str]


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


@app.post("/api/v1/admin/integrations/{provider_id}/test", tags=["administration"])
async def test_provider_connection(
    provider_id: str,
    _: None = Depends(require_admin),
) -> dict[str, str]:
    """Run a supported provider's safe connectivity check without exposing secrets."""
    if provider_id not in _PROVIDER_IDS:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Unknown provider")
    if provider_id != "capital_com":
        raise HTTPException(
            status_code=status.HTTP_501_NOT_IMPLEMENTED,
            detail="A connection test is not implemented for this provider yet",
        )
    try:
        credentials = await load_credentials(get_settings())
    except (VaultStorageError, VaultConfigurationError) as exc:
        logger.warning("admin provider test unavailable provider=%s", provider_id)
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Credential storage is unavailable",
        ) from exc
    provider_credentials = credentials.get(provider_id)
    if not provider_credentials:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Save this provider's credentials before testing",
        )
    try:
        result = await test_capital_com(provider_credentials)
    except CapitalComConnectionError as exc:
        logger.warning("admin provider test failed provider=%s reason=%s", provider_id, str(exc))
        error_status = (
            status.HTTP_401_UNAUTHORIZED
            if str(exc) == "authentication_failed"
            else status.HTTP_429_TOO_MANY_REQUESTS
            if str(exc) == "rate_limited"
            else status.HTTP_502_BAD_GATEWAY
        )
        raise HTTPException(
            status_code=error_status,
            detail="Provider connection test failed: " + str(exc),
        ) from exc
    logger.info("admin provider test passed provider=%s", provider_id)
    return result


@app.get("/api/v1/admin/credentials", tags=["administration"])
async def credential_status(
    _: None = Depends(require_admin),
) -> dict[str, list[dict[str, str | bool]]]:
    """Return configured-provider metadata only; never return credential values."""
    try:
        credentials = await load_credentials(get_settings())
    except (VaultStorageError, VaultConfigurationError) as exc:
        logger.warning("admin credential status unavailable")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Credential storage is unavailable",
        ) from exc
    return {
        "providers": [
            {"id": provider_id, "configured": True}
            for provider_id in sorted(credentials)
        ]
    }


@app.put("/api/v1/admin/credentials/{provider_id}", tags=["administration"])
async def save_provider_credentials(
    provider_id: str,
    payload: CredentialSubmission,
    _: None = Depends(require_admin),
) -> dict[str, str | bool]:
    """Validate and encrypt one provider's credentials without returning secrets."""
    if provider_id not in _PROVIDER_IDS:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Unknown provider")
    try:
        document = await load_credentials(get_settings())
        document[provider_id] = payload.credentials
        await save_credentials(get_settings(), document)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Credential fields are incomplete or invalid",
        ) from exc
    except (VaultStorageError, VaultConfigurationError) as exc:
        logger.warning("admin credential save unavailable provider=%s", provider_id)
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Credential storage is unavailable",
        ) from exc
    logger.info("admin credential saved provider=%s", provider_id)
    return {"provider": provider_id, "saved": True}


@app.delete("/api/v1/admin/credentials/{provider_id}", tags=["administration"])
async def remove_provider_credentials(
    provider_id: str,
    _: None = Depends(require_admin),
) -> dict[str, str | bool]:
    """Remove one provider's encrypted credentials without exposing their values."""
    if provider_id not in _PROVIDER_IDS:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Unknown provider")
    try:
        document = await load_credentials(get_settings())
        if provider_id not in document:
            return {"provider": provider_id, "deleted": False}
        document.pop(provider_id)
        if document:
            await save_credentials(get_settings(), document)
        else:
            await delete_credentials(get_settings())
    except (VaultStorageError, VaultConfigurationError) as exc:
        logger.warning("admin credential delete unavailable provider=%s", provider_id)
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Credential storage is unavailable",
        ) from exc
    logger.info("admin credential deleted provider=%s", provider_id)
    return {"provider": provider_id, "deleted": True}
