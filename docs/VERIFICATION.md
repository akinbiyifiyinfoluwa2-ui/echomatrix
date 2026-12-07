# Verification and Release Plan — Level 1

## Level 1 acceptance checklist
- [x] Fresh project boundary documented; old implementation is not imported.
- [x] Initial architecture and dependency direction documented.
- [x] Free-first technical baseline selected without promising unlimited hosting/API usage.
- [x] Asset-neutral logical data model documented.
- [x] Secrets and read-only permissions policy documented.
- [x] Verification plan and production-deployment gates documented.
- [ ] Repository history/branches/tags reviewed and old public history disposition decided.
- [ ] Repository renamed to QuantLab, if GitHub UI/admin capability permits.
- [ ] Architecture reviewed against selected hosting/database/data-provider terms before implementation.

Level 1 remains **in progress** until the remaining items are resolved.

## Level 2 engineering gates
- Reproducible project setup from a clean checkout.
- Dependency lockfiles and pinned supported runtime versions.
- Linting, formatting, static type checks, and unit tests.
- PostgreSQL integration tests against the same major version intended for deployment.
- Database migrations apply cleanly to an empty database and can be checked for drift.
- API health/readiness endpoints distinguish process health from dependency health.
- No secret values appear in source, build output, test logs, or API responses.
- CI must fail on test failure, lint/type errors, or secret scanning findings.

## Later quantitative validation
Backtesting must include:
- Out-of-sample and walk-forward evaluation.
- Look-ahead and survivorship-bias controls where applicable.
- Explicit spread, commission, slippage, financing/funding, and market-hours assumptions.
- No use of future candle information in signal generation.
- Baselines and benchmark comparisons.
- Drawdown, volatility, exposure, turnover, and risk-adjusted metrics.
- Reproducible runs with immutable inputs and versioned engine/strategy.

## Deployment gate
Do not deploy a production system until hosting and database limits, sleep behaviour, backup/export capability, region, data-processing terms, and secret-management support have been checked against current official documentation. A free tier is acceptable for a prototype only if its limits are visible and the application handles exhaustion safely.
