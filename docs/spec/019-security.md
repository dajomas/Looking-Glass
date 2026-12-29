# SPEC-019: Security

Hidden information never reaches a player's browser, every DM feature checks
campaign rights, and sessions, sign-in, uploads and Scrying Glass credentials
are protected.

## Behaviour

- **Players never receive** the original or alternate artwork, walls, notes,
  passage data or anything DM-only: there is no such route on the viewer port.
  Fog edges are feathered inward and wall pixels go to the nearer room.
  Undiscovered secrets and Exit hints are never drawn; passage markers carry
  only the player label. The viewer state holds the map name, size, versions,
  revealed bounds and image URL; room bounds only for revealed areas.
- Room notes are rendered with HTML escaped and sanitised; images are not
  rendered.
- **Access:** all permission decisions live in `rbac.py`; handlers load a record
  and check access in one step (`web/access.py`). An unassigned viewer gets 404,
  not 403. DM features exist only on the admin application.
- **Sessions** are bound to one portal (`lg_admin_session`, `lg_viewer_session`).
  The token is 32 random bytes; only its SHA-256 hash is stored. Cookies are
  `HttpOnly`, `SameSite=Lax`, `Secure` with `security.secure_cookies`; they last
  `security.session_hours`. Passwords are hashed with scrypt. A user who must
  change their password can only use the account page and log out; return
  targets are local paths only.
- **Revocation** (after the database change is committed): logout ends that
  session; a password change by the user ends their other sessions; a reset by a
  superadmin (or the CLI), a role change or deactivation ends all; removal from
  a campaign closes that user's player connections for it. Player connections
  are re-checked before delivering events and at least every 15 seconds.
- **CSRF:** every state-changing request needs the session's CSRF token (form
  field `csrf_token` or header `X-CSRF-Token`), including backup downloads.
- **Sign-in:** `POST /login` requires a same-origin `Origin` (or `Referer`);
  otherwise 403. After `security.login_max_failures` failures per address and
  user name within `security.login_lockout_seconds`, attempts are refused until
  the window passes (at most 4,096 pairs tracked, in memory).
- **Uploads:** size limited by `storage.max_upload_mb`, pixels by
  `storage.max_image_pixels`; images are decoded and re-encoded as PNG; wall
  files parsed strictly (ZIPs at most 2,000 entries and 150 MiB unpacked, no
  nesting, absolute paths or traversal; URLs inside are never fetched); backup
  ZIPs are checked for schema, tables, columns, entry count and size before
  anything is replaced.
- **Scrying Glass credentials:** campaign tokens are encrypted with Fernet under
  a key derived (HKDF-SHA256) from the environment variable named by
  `scrying_glass.secret_key_env`, never stored; without a key nothing is stored.
  Tokens are never sent to a browser, logged, or put in backups, copies or
  checkpoints. Connections only go to `scrying_glass.connection_origins`. TLS is
  verified, redirects and environment proxies ignored, responses limited to
  2 MiB, upstream bodies never shown.
- DM data and player images are sent with `Cache-Control: no-store`; map storage
  is never served statically.

## Sources

- [Security](../../wiki/technical/security.md)
- [docs/rbac.md](../rbac.md)
