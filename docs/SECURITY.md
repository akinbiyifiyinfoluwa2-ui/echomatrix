# Security and Secrets — Level 1

## Threat model
QuantLab may eventually hold user accounts, API credentials, market data, and research outputs. Treat the repository, browser, logs, CI output, and support exports as potentially visible to others.

## Non-negotiable controls
1. **No secrets in Git.** Never commit environment files containing values, tokens, passwords, private keys, cookies, or database URLs.
2. **Backend-only provider credentials.** The browser must never receive provider secrets, even temporarily.
3. **Write-only secret handling.** After a credential is saved, return only metadata such as provider, label, safe suffix where appropriate, validation status, and last-tested time. Never provide a read-back endpoint.
4. **Encryption at rest.** If credentials are persisted, encrypt them with authenticated encryption using a key held outside the database and outside source control. Key rotation and recovery must be designed before production.
5. **Redaction.** Remove credentials, authorization headers, query-string tokens, and sensitive account data from application logs, traces, error reports, and CI output.
6. **Least privilege.** Use read-only provider scopes wherever available. Live trading permissions are not requested or stored in the initial system.
7. **Transport security.** Production traffic must use HTTPS. Database connections must use TLS where supported.
8. **Input validation.** Validate provider responses and all user-supplied symbols, timeframes, strategy parameters, and URLs. Do not allow arbitrary URL fetching from the dashboard.
9. **Access control.** Enforce authorization server-side for every user-owned resource. UI hiding is not authorization.
10. **Dependency hygiene.** Pin dependencies, review advisories, and update through tested changes.

## Secret lifecycle
- User submits a provider credential over HTTPS.
- Backend validates its format and, where safe, performs a minimal read-only connection test.
- Backend encrypts it before persistence.
- API response confirms save/test status only; plaintext is discarded from application state as soon as practical.
- Provider adapter decrypts only at the point of use.
- Logs and errors are redacted.
- Deletion removes the encrypted credential and associated metadata according to the retention policy.

## Public repository controls
- Keep only examples with clearly fake placeholders in environment example files.
- Add environment files, local databases, credential exports, and build artefacts to ignore rules.
- Enable secret scanning and push protection where available.
- Review all branches, tags, releases, and historical commits before treating a repository reset as a security purge. Replacing current branch contents does not erase old Git objects or other refs.
- If a real secret is ever committed, revoke/rotate it immediately. History rewriting alone is not a substitute for rotation.

## Initial permission model
- Market data: read-only.
- Broker account data: optional read-only, only after explicit user connection.
- Paper portfolio: create/update simulated positions only.
- Live order execution: disabled by design in the initial release.
- Administrative actions: restricted and audited.

This document is a baseline, not a claim that a production security audit has passed.


## Dashboard integration catalog
The backend exposes `GET /api/v1/integrations/catalog` as a non-secret contract for the dashboard. It describes provider names, categories, purposes, and required form fields. Protected administrator endpoints now support listing configured-provider metadata, saving credentials, and deleting credentials. Credential values are write-only: no API response returns them. Browser-cookie mutations require the CSRF token; bearer-token clients use explicit authorization headers.

Capital.com is represented as read-only within QuantLab. The application must not call order-placement, position-modification, or account-changing endpoints. A provider API key may have broader permissions at the provider; users should create the narrowest available key and disable trading permissions where the provider supports it.


## Current administration-authentication status
The API now has a server-side administrator bearer-token check and a protected session-verification endpoint. Production configuration refuses to start without both `QUANTLAB_ADMIN_TOKEN` and `QUANTLAB_VAULT_KEY`. These values are excluded from configuration representations.

This is an API security building block, not a completed browser login system. Do not embed the administrator token in frontend JavaScript, local storage, a public page, or a GitHub file. Before enabling browser credential-management routes, implement a secure login/session flow using HTTPS, HttpOnly and SameSite cookies, CSRF protection, rate limiting, and audit events. The credential vault must also be connected to the server-side database with no secret read-back endpoint.


## Encrypted vault storage implementation status
A server-only storage service now encrypts the provider credential document with the deployment-held Fernet key before writing the ciphertext to the existing `quantlab_secret_vault` row in Supabase. It validates provider IDs and exact required fields before encryption, and validates the decrypted document before use. Storage failures fail closed. The service is now reachable only through authenticated write-only administrator routes. The routes return provider IDs and operation status, never decrypted credential values. Its automated tests mock the database boundary; a live Supabase round-trip has not yet been performed.


## Browser session implementation status
The API now supports password exchange for a signed eight-hour administrator session. The session cookie is HttpOnly, SameSite=Strict, and Secure in production; a separate CSRF token is returned to the same-origin dashboard and is required for cookie-authenticated state-changing requests. Login rejects requests whose Origin does not match the API origin. Logout clears both cookies.

This is a single-administrator foundation, not a complete production authentication service. Before public production exposure, enforce HTTPS at the hosting edge, configure edge-level rate limiting and monitoring for login attempts, set trusted proxy behavior deliberately, and perform a security review. The application applies a basic per-process lockout after five failed attempts in fifteen minutes. This is defense in depth only: production must also enforce shared rate limits at the hosting edge because process-local counters do not coordinate across multiple workers or instances. Do not expose credential write/delete routes until those controls, audit events, and live vault verification are complete.


## Credential-management API status
The administrator API provides:
- `GET /api/v1/admin/credentials`: configured provider IDs only.
- `PUT /api/v1/admin/credentials/{provider_id}`: validate, encrypt, and save the provider fields.
- `DELETE /api/v1/admin/credentials/{provider_id}`: remove one provider's saved fields.

Every route requires administrator authentication. Cookie-authenticated writes require CSRF validation. Logs record only the operation and provider ID, never submitted values. Automated tests mock the vault/database boundary; the endpoints are not production-ready until the live Supabase round-trip, deployment secret configuration, HTTPS, and edge-level rate limiting have been verified.
