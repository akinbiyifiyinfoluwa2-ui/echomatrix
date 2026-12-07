# Data Model — Level 1

This is a logical model, not yet a production migration. Physical schema and indexes will be validated during Level 2.

## Core entities
- **User** — identity and account status; credentials are managed separately.
- **Provider** — provider catalogue, capabilities, rate limits, and terms metadata.
- **ProviderCredential** — encrypted credential payload plus non-secret metadata; never return ciphertext or plaintext to clients.
- **Instrument** — canonical asset identity: asset class, base/quote where applicable, venue, currency, and display metadata.
- **ProviderInstrument** — mapping between canonical instrument and provider-specific symbol.
- **MarketDataBatch** — ingestion provenance, requested range, status, and quality summary.
- **Bar** — canonical OHLCV candle with instrument, timeframe, open/close timestamps, and source metadata.
- **QuoteSnapshot** — point-in-time bid/ask/last data with source timestamp and freshness.
- **Strategy** — versioned strategy definition and parameter schema.
- **BacktestRun** — strategy version, data range, dataset/version references, assumptions, engine version, and status.
- **BacktestTrade** — simulated entry/exit, fees, slippage, and outcome.
- **Portfolio** — paper portfolio configuration and base currency.
- **Position** — simulated exposure, quantity, average price, and valuation timestamp.
- **RiskSnapshot** — exposure, leverage, drawdown, concentration, and risk-limit results.
- **ResearchJob** — queued task, inputs, state, attempts, and timestamps.
- **AuditEvent** — security-sensitive or administrative event with actor, action, target, and timestamp.

## Data integrity rules
- Canonical instrument IDs are independent of provider symbols.
- A candle is unique by canonical instrument, timeframe, and opening timestamp, with source/provenance retained.
- All timestamps are stored in UTC; presentation converts to the user's selected timezone.
- Prices and quantities use decimal-safe representations, not binary floating point for persisted financial values.
- Backtests must pin strategy version, engine version, dataset identity, fees, and slippage assumptions.
- Missing data is represented as missing; never fill it silently without a recorded policy.
- Deletions and corrections to market data must be auditable.

## Retention and tenancy
The first implementation must decide whether data is global shared market data or user-owned. Credentials, portfolios, strategies, and private research are user-scoped. Every user-owned table must carry an ownership boundary and enforce it in queries and authorization. Shared market data must be separated from private account data.

## Not yet approved
No migration should be generated until PostgreSQL-specific constraints, partitioning needs, retention, indexes, and tenant isolation have been reviewed in Level 2.
