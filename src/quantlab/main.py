"""HTTP application entry point for QuantLab."""

from fastapi import Depends, FastAPI
from fastapi.responses import JSONResponse

from quantlab import __version__
from quantlab.auth import require_admin
from quantlab.config import get_settings
from quantlab.database import probe_database
from quantlab.providers import list_providers

settings = get_settings()

app = FastAPI(
    title="QuantLab API",
    version=__version__,
    description="Read-only financial research and analytics API.",
)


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


@app.get("/api/v1/admin/session", tags=["administration"])
async def admin_session(_: None = Depends(require_admin)) -> dict[str, bool]:
    """Confirm that the caller is authorized to manage private integrations."""
    return {"authenticated": True}


@app.get("/api/v1/integrations/catalog", tags=["integrations"])
async def integration_catalog() -> dict[str, list[dict[str, object]]]:
    """List supported providers and credential form metadata, never credentials."""
    return {"providers": list_providers()}
