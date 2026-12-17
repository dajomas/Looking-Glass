# I14: per-campaign Scrying Glass connection, Looking Glass groundwork (2026-12-15)

Requested 2026-12-15 (TODO record `docs/todo/022-scrying-glass-integration-2026-12-15.md`,
prompt for the Scrying Glass project `docs/todo/023-…`). The user approved
starting with the Looking Glass side before the Scrying Glass API exists, and
adding `cryptography` as a requirement. Version 2.3.0 (MINOR).

## What is built

- Configuration: `scrying_glass.connection_origins` (allow-list, normalised,
  validated at start-up as a `ConfigError`) and `scrying_glass.secret_key_env`
  (default `LG_SECRET_KEY`). `services/scrying_glass.normalize_origin`,
  `connection_settings`.
- `services/secret_box.py`: Fernet with a key derived by HKDF-SHA256 from the
  environment secret (≥ 32 characters). A changed key gives a clear error and the
  campaign must be connected again.
- Schema step 20: `scrying_glass_connections` (one row per campaign, cascade on
  delete; encrypted token, linked campaign ID/name, token name, scopes, expiry,
  connected by/at, last check status/message) and `campaigns.scrying_glass_hint`.
- `services/scrying_glass_connection.py`: availability, origin and token text
  checks, provisional client (`whoami`, `campaign_setups`; no proxies, no
  redirects, TLS verified, 2 MiB limit, safe error texts with a status), storage
  (`save`, `record_check`, `delete`, `token_for`, `public`), hints, a bounded
  per-campaign setup cache (60 s, failures 30 s) and `source_for`, which adapts a
  connection to the existing catalog shape so all matchers stay unchanged.
- Routes: `POST /campaigns/{id}/scrying-glass/connect|test|disconnect` (CSRF,
  campaign managers; network call outside DB transactions).
- Campaign page section `#scrying-glass-connection` (status, linked campaign,
  server, token name, scopes, expiry, times; write-only password field).
- Room matching uses the connection when present: `scrying-glass/access`,
  `scrying-glass/check`, `room-list` and `room-name-overlay`.
- Backups carry `scrying_glass_link` (hint only); restore sets the hint on an
  unconnected target and leaves a connected one alone. Campaign copies get the
  hint, never the connection. Readiness warns about failed or expired
  connections.

## Decisions

- Backups, restores and copies need a new token (user, 2026-12-15).
- When both a campaign token and the server-wide account exist, the token wins.
- A token whose `whoami` returns another campaign than the linked one is
  reported as an error by **Test connection**; reconnecting relinks.
- Connecting requires `read` scope.

## Provisional

The client follows the proposed contract:
`GET /api/integration/v1/whoami` →
`{"token": {"name", "scopes", "expires_at"}, "campaign": {"id", "name"}}` and
`GET /api/integration/v1/campaigns/{id}` → `{"setups": [name | {"name"}]}`. When
the Scrying Glass project publishes its summary, align `parse_identity`,
`parse_setups` and the paths; nothing else depends on the wire format.

## Tests

- `test_scrying_glass_connection.py` (35): secret box, settings, availability,
  origin/token checks, client request and every error class (no secrets in
  messages), parsing, storage never exposing the token, changed key, missing
  key, matching through the connection with caching, failure caching, backups
  (hint only, no token or ciphertext in the ZIP, restore rules, invalid hints,
  legacy schema 19), copies, cascade delete, readiness.
- `test_scrying_glass_connection_web.py` (7): connect/test/disconnect over HTTP,
  token never in the page, invalid input without network, rejected token not
  stored, failed test recorded, another-campaign token, CSRF, other DM,
  superadmin, unavailable server, room list using the connection.
- Updated: schema 20 in the archive portability and upgrade-invariant tests.
- No e2e journey yet: it needs a Scrying Glass server with campaign tokens.

## CI

- Run 49628515660 (7fd9434, 2.3.0): all five jobs green, including the
  container build with `cryptography`.

## Aligned with the published API (2.3.3)

The Scrying Glass project published API v1 on 2026-12-15
(`docs/todo/024-scrying-glass-integration-api-2026-12-15.md`). `whoami` and
`campaigns/{id}` match what was built (setups as `{"id", "name"}` objects were
already accepted). Added: Scrying Glass JSON errors (`{"error", "message"}`)
are shown to the DM with their code kept on the exception (`code`) for later
items (`campaign_not_active`, `stale_revision`, `cursor_expired`), bounded to 4
KiB / 300 characters, single line, and dropped when they contain `sgc_` or the
token. Tests: error messages with codes, fallbacks, published v1 answers.

## Status

Aligned with Scrying Glass API v1 in 2.3.3. Accepted by the user on 2026-12-15:
a live campaign connected to a local Scrying Glass (http://localhost:3000) with
a read-and-write token; I14 and I8 closed. I9–I13 can now be built on the
connection. I8 is covered by the same work (link by ID) and stays
open with I14.
