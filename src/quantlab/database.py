"""Minimal server-side Supabase connectivity probe."""

import asyncio
import urllib.error
import urllib.request

from quantlab.config import Settings


def _probe(settings: Settings) -> bool:
    """Check access to an existing QuantLab table without reading application data."""
    if not settings.supabase_configured:
        return False

    request = urllib.request.Request(
        f"{settings.supabase_url}/rest/v1/ql_datasets?select=id&limit=1",
        headers={
            "apikey": settings.supabase_secret_key or "",
            "Authorization": f"Bearer {settings.supabase_secret_key}",
            "Accept": "application/json",
        },
    )
    try:
        with urllib.request.urlopen(request, timeout=5) as response:
            return 200 <= response.status < 300
    except (urllib.error.HTTPError, urllib.error.URLError, TimeoutError, OSError):
        return False


async def probe_database(settings: Settings) -> bool:
    """Run the blocking HTTP probe without blocking the async event loop."""
    return await asyncio.to_thread(_probe, settings)
