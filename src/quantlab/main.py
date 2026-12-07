"""HTTP application entry point for QuantLab."""

from fastapi import FastAPI

from quantlab import __version__
from quantlab.config import get_settings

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
async def readiness_check() -> dict[str, str]:
    """Report application readiness; dependency checks will be added with infrastructure."""
    return {"status": "ready"}


@app.get("/api/v1/system", tags=["system"])
async def system_info() -> dict[str, str]:
    """Expose non-sensitive service metadata only."""
    return {
        "service": "quantlab-api",
        "version": __version__,
        "environment": settings.environment,
    }
