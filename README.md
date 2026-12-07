# QuantLab

**A clean, modular financial research and analytics platform.**

QuantLab is being rebuilt from a fresh baseline. Its first releases focus on reliable market-data ingestion, research, reproducible backtesting, portfolio/risk analytics, and a usable dashboard.

## Operating principles
- Read-only market connectivity and paper research first. Live order execution is out of scope until separately designed, reviewed, and explicitly authorised.
- Provider-neutral adapters: integrations must be replaceable without rewriting the research engine.
- Secrets stay server-side, encrypted at rest where persisted, and are never returned after save.
- Reproducible research: version strategies, data sources, assumptions, fees, and test results.
- Small verified milestones. A level is complete only when its acceptance checks pass.

## Project status
| Level | Scope | Status |
|---|---|---|
| 1 | Foundation and architecture | In progress |
| 2 | Core infrastructure | In progress |
| 3 | Market-data connectivity | Not started |
| 4 | Intelligence and analytics engine | Not started |
| 5 | Strategy laboratory and backtesting | Not started |
| 6 | Portfolio and risk intelligence | Not started |
| 7 | Research automation | Not started |
| 8 | Integrations and observability | Not started |
| 9 | Dashboard | Not started |
| 10 | Independent verification and release | Not started |

See the [deployment guide](docs/DEPLOYMENT.md), [architecture](docs/ARCHITECTURE.md), [security model](docs/SECURITY.md), [data model](docs/DATA_MODEL.md), and [verification plan](docs/VERIFICATION.md).

## Run locally
Requires Python 3.12 or newer.

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[dev]"
uvicorn quantlab.main:app --reload
```

The service exposes `/healthz`, `/readyz`, and `/api/v1/system`. Copy `.env.example` to `.env` only for local configuration; never put credentials in Git.

## Public repository warning
Never commit API keys, passwords, tokens, private account identifiers, production database URLs, or encryption keys. Public visibility does not itself provide a secrets manager.

## Licence
No open-source licence has been selected yet. Until one is added, normal copyright applies; public visibility does not itself grant permission to reuse the code.
