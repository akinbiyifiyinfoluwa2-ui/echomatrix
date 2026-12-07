"""HTTP application entry point for QuantLab."""

from fastapi import FastAPI

from quantlab import __version__

app = FastAPI(
    title="QuantLab API",
    version=__version__,
    description="Read-only financial research and analytics API.",
)


@app.get("/healthz", tags=["operations"])
async def health_check() -> dict[str, str]:
    """Return process health without exposing configuration or credentials."""
    return {
        "status": "ok",
        "service": "quantlab-api",
        "version": __version__,
    }
