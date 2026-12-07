# Verification and Release Plan

## Level 1 acceptance checklist
- [x] Fresh project boundary documented; old implementation is not imported.
- [x] Initial architecture and dependency direction documented.
- [x] Free-first technical baseline selected without promising unlimited hosting/API usage.
- [x] Asset-neutral logical data model documented.
- [x] Secrets and read-only permissions policy documented.
- [x] Verification plan and production-deployment gates documented.
- [ ] Repository history/branches/tags reviewed and old public history disposition decided.
- [x] Repository naming decision closed: continue in the existing repository name.
- [ ] Architecture reviewed against selected hosting/database/data-provider terms before deployment.

Level 1 is still in progress because the public Git history and provider/deployment terms need a final review.

## Level 2 engineering gates
- [x] Minimal FastAPI application and versioned system metadata endpoint.
- [x] Process health and application readiness endpoints.
- [x] Validated non-secret runtime configuration.
- [x] Unit tests for health, readiness, system metadata, and configuration validation.
- [x] GitHub Actions CI workflow registered.
- [ ] Confirmed successful GitHub Actions run on the current commit.
- [ ] Dependency lockfile and reproducible clean-install verification.
- [ ] Static type checking and formatting checks.
- [ ] PostgreSQL integration tests and migration checks once database architecture is selected.
- [ ] Secret scanning and dependency vulnerability checks in CI.

## Later quantitative validation
Backtesting must include out-of-sample and walk-forward evaluation, look-ahead and survivorship-bias controls where applicable, explicit spread/commission/slippage/financing assumptions, benchmark comparisons, drawdown and exposure metrics, and reproducible runs with immutable inputs and versioned strategies.

## Deployment gate
Do not deploy a production system until hosting and database limits, sleep behaviour, backup/export capability, region, data-processing terms, and secret-management support have been checked against current official documentation. A free tier is acceptable for a prototype only if its limits are visible and the application handles exhaustion safely.
