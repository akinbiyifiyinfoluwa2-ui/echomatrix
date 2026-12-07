# Provider Connectivity Checks

## Capital.com

QuantLab's first provider connection test targets the Capital.com **demo** API host only:

- Base URL: `https://demo-api-capital.backend-capital.com`
- Authentication: `POST /api/v1/session` with the API key in `X-CAP-API-KEY` and the API key's custom password in the request body.
- Data probe: `GET /api/v1/markets?searchTerm=Gold`.
- Cleanup: `DELETE /api/v1/session` using the temporary session headers.

The test reports only whether authentication and the market-data request succeeded. It never returns account balances, account identifiers, session tokens, API keys, or passwords.

The implementation does not call order, position, working-order, account-switching, account top-up, or other dealing endpoints. QuantLab does not implement live Capital.com connectivity in this milestone. The dashboard button is explicitly labelled **Test demo connection**.\n\n**Important key-permission limitation:** Capital.com states that its generated API keys currently have trading privileges and that read-only API keys are not available. QuantLab restricts its own code path to read-only calls, but the underlying key itself is not a read-only credential. Use a demo account for this integration and do not assume the API key is harmless if exposed.

Capital.com documents a 10-minute session lifetime and a limit of one new session per second per API key. Avoid repeated manual testing; rate-limit responses are surfaced as a safe status.

## Other integrations

Other provider cards can save credentials, but their connection tests are not implemented yet. A saved credential means only that the encrypted vault accepted it. It must not be presented as a verified live connection.

## Security

- Provider credentials are loaded only on the server after administrator authorization.
- Test responses contain status metadata only.
- Temporary session tokens remain in process memory and are used only for the read-only market-data request and session cleanup.
- Provider errors are normalized; raw upstream response bodies and secret values are not returned to the browser.
