"""Safe, declarative catalog for dashboard-managed integrations.

This catalog describes credential fields only. It never stores or returns secrets.
"""

from typing import TypedDict


class CredentialField(TypedDict):
    name: str
    label: str
    input_type: str
    required: bool


class Provider(TypedDict):
    id: str
    name: str
    category: str
    purpose: str
    access_mode: str
    fields: list[CredentialField]


def _field(name: str, label: str, input_type: str = "password") -> CredentialField:
    return {
        "name": name,
        "label": label,
        "input_type": input_type,
        "required": True,
    }


PROVIDERS: tuple[Provider, ...] = (
    {
        "id": "supabase",
        "name": "Supabase",
        "category": "database",
        "purpose": "QuantLab PostgreSQL storage and application data",
        "access_mode": "server-side database access",
        "fields": [
            _field("project_url", "Project URL", "url"),
            _field("secret_key", "Secret key"),
        ],
    },
    {
        "id": "capital_com",
        "name": "Capital.com",
        "category": "broker",
        "purpose": "Market prices and read-only account information",
        "access_mode": "read-only in QuantLab; order execution disabled",
        "fields": [
            _field("api_key", "API key"),
            _field("identifier", "Account identifier", "text"),
            _field("password", "API key custom password"),
        ],
    },
    {
        "id": "gemini",
        "name": "Google Gemini",
        "category": "ai",
        "purpose": "AI-assisted research and analysis",
        "access_mode": "model inference",
        "fields": [_field("api_key", "API key")],
    },
    {
        "id": "nvidia",
        "name": "NVIDIA",
        "category": "ai",
        "purpose": "AI model inference through NVIDIA services",
        "access_mode": "model inference",
        "fields": [_field("api_key", "API key")],
    },
    {
        "id": "tickerlayer",
        "name": "TickerLayer",
        "category": "market_data",
        "purpose": "Market data and instrument information",
        "access_mode": "read-only data access",
        "fields": [_field("api_key", "API key")],
    },
    {
        "id": "twelvedata",
        "name": "Twelve Data",
        "category": "market_data",
        "purpose": "Historical and real-time market data",
        "access_mode": "read-only data access",
        "fields": [_field("api_key", "API key")],
    },
    {
        "id": "massive",
        "name": "Massive",
        "category": "market_data",
        "purpose": "Market prices and historical data",
        "access_mode": "read-only data access",
        "fields": [_field("api_key", "API key")],
    },
    {
        "id": "firecrawl",
        "name": "Firecrawl",
        "category": "research",
        "purpose": "Web research and source extraction",
        "access_mode": "read-only research",
        "fields": [_field("api_key", "API key")],
    },
)


def list_providers() -> list[Provider]:
    """Return a fresh JSON-serializable provider catalog without credentials."""
    return [
        {
            **provider,
            "fields": [dict(field) for field in provider["fields"]],
        }
        for provider in PROVIDERS
    ]
