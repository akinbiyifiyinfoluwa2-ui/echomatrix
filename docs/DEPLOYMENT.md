# Deployment

## Target

The GitHub repository `akinbiyifiyinoluwa2-ui/echomatrix` is the source of truth for this clean QuantLab build. The Render blueprint in the repository creates a separate service named `quantlab-core-api`; it does not modify any older QuantLab or EchoMatrix services.

The blueprint uses Render's **free** web-service plan in Frankfurt. Free services may sleep after inactivity and take time to wake. This is suitable for initial testing, not a guaranteed always-on production service.

## Deploy

1. Open the Render dashboard and create a new Blueprint from this GitHub repository.
2. Select the repository's `main` branch and review the `render.yaml` blueprint.
3. Render will request the four values marked `sync: false`. Enter them in Render's secure environment-variable form; never commit them to GitHub or paste them into chat.
4. Apply the blueprint. The service builds with `pip install -e .`, starts with Uvicorn, and uses `/healthz` for its process health check.

## Required server-only variables

| Variable | Purpose |
|---|---|
| `SUPABASE_URL` | HTTPS URL of the QuantLab Supabase project |
| `SUPABASE_SECRET_KEY` | Supabase server-side service-role/secret key; privileged and never browser-visible |
| `QUANTLAB_ADMIN_TOKEN` | Long random administrator login token |
| `QUANTLAB_VAULT_KEY` | Fernet key used to encrypt provider credentials before storage |

Generate a Fernet key in a trusted Python environment with:

```bash
python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
```

Generate an administrator token with:

```bash
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

Store both outputs directly in Render's environment settings or a password manager. Keep a secure backup of the Fernet key: losing it makes previously encrypted credentials unrecoverable. Do not reuse the administrator token as the encryption key.

## Verification after deployment

- `GET /healthz` must return HTTP 200. This confirms the API process is responding.
- `GET /readyz` must return HTTP 200 with `status: ready`. HTTP 503 means Supabase is not configured or reachable; do not call the deployment ready.
- `GET /api/v1/system` must report the expected service version and `database_configured: true`.
- Sign in through the dashboard using the administrator token.
- Save a low-risk test provider credential, refresh the page, and confirm the provider shows as configured without returning the secret value.
- Remove the test credential after the persistence check.
- Test Capital.com only against its demo environment. The key itself may carry broader privileges at the provider; QuantLab's test path must remain read-only.

## Security boundary

The dashboard's provider credentials are encrypted server-side and stored in the QuantLab Supabase vault. The Supabase secret key, Fernet key, and administrator token belong only in Render's server environment. Never use a `VITE_` or `NEXT_PUBLIC_` prefix for secrets. QuantLab is analytics-only: no live order placement or account mutation is part of this service.

## Existing services

Do not repoint, rename, delete, or overwrite an older Render service as part of this deployment. The blueprint intentionally names a new service so the clean GitHub build can be tested independently before any cutover.
