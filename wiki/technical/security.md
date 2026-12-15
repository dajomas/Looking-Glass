# Security

## What players can never receive

The viewer portal is built so that hidden information cannot leak to a player's
browser:

- Players receive only server-composited, fogged images. There is no route on
  the viewer port for the original artwork, alternate artwork, walls, notes,
  passage data or anything else DM-only.
- Fog edges are feathered inward and wall pixels are assigned to the nearer
  room, so a revealed room never exposes pixels of a hidden one.
- Arrows of undiscovered secrets and Exit hints are never drawn on the player
  image. Passage markers carry only the player label; no destination, name or
  note.
- The viewer state response contains the map name, size, versions, the bounds
  of the revealed region and the image URL. Room bounds for zooming are only
  returned for revealed areas.
- Room notes are rendered with HTML escaped and the output sanitised; images
  are not rendered, so notes cannot load remote content.

## Roles and campaign access

Every permission decision lives in `python/looking_glass/rbac.py`; route
handlers use helpers in `web/access.py` (`campaign_for_manage`,
`campaign_for_view`, `map_for_manage`, ...) that load a record and check access
in one step. See [Roles and permissions](../user/roles-and-permissions.md).

A viewer asking for a campaign they are not assigned to gets 404, not 403, so
ids cannot be probed. Every DM feature is mounted only on the admin
application.

## Sessions

- Sessions are bound to one portal. The cookies are `lg_admin_session` and
  `lg_viewer_session`; an admin session never authenticates on the viewer port,
  or the other way round.
- The token is 32 random bytes; the database stores only its SHA-256 hash.
- Cookies are `HttpOnly`, `SameSite=Lax`, and `Secure` when
  `security.secure_cookies` is on. Sessions last `security.session_hours`.
- Passwords are hashed with scrypt.

A user with **must change password** can only use the account page and log out
until the password is changed; the viewer WebSocket refuses such sessions.
After the change the user continues to the page they were opening (only local
paths are accepted as return targets).

## Revocation

These end sessions and close the affected live player connections after the
database change is committed:

| Event | Effect |
|---|---|
| Logout | That session |
| Password change by the user | All other sessions of the user; the current one stays |
| Password reset by a superadmin (or `reset-password` CLI) | All sessions of the user |
| Role change or deactivation | All sessions of the user |
| Removal from a campaign | That user's player connections for the campaign |

Each player connection is also re-checked (session valid, account active, no
pending password change, campaign access) before events and status reports are
delivered and at least every 15 seconds while idle. The immediate disconnect
works within one server process; network delays can extend the interval.

## CSRF

Every state-changing request needs the session's CSRF token, as a hidden form
field `csrf_token` or an `X-CSRF-Token` header. This includes campaign backup
downloads, which are POST requests. Read-only GET routes do not need it.

## Sign-in

- **Same-origin check.** `POST /login` on either portal requires an `Origin`
  header (or, when Origin is absent, a `Referer`) with the same scheme, host and
  port as the request. Missing, `null`, malformed or cross-origin values get
  403. Behind a proxy, see [deployment](deployment.md#reverse-proxy-nginx).
- **Throttling.** After `security.login_max_failures` failures for one address
  and user name within `security.login_lockout_seconds`, further attempts are
  refused until the window passes. A successful sign-in clears the counter. The
  throttle tracks at most 4,096 address/user name pairs and keeps at most the
  failure threshold of timestamps per pair; when full, new pairs are refused
  until entries expire. The state is in memory and resets on restart.

## Uploads

- Upload size is limited by `storage.max_upload_mb`; decoded images by
  `storage.max_image_pixels`.
- Images are decoded and re-encoded as PNG before storage.
- Wall files are parsed strictly: non-finite numbers, impossible sizes and
  malformed records are rejected. ZIP packs are limited to 2,000 entries and
  150 MiB unpacked; nested archives, absolute paths and path traversal are
  rejected. URLs and file paths inside wall files are never fetched.
- Campaign backup ZIPs are checked for schema, tables, columns, entry count and
  unpacked size before anything is replaced.

## Scrying Glass credentials

- **Campaign tokens** are pasted by the DM and stored in the
  `scrying_glass_connections` table, encrypted with Fernet (AES-128-CBC with
  HMAC-SHA256). The key is derived with HKDF-SHA256 from the environment
  variable named by `scrying_glass.secret_key_env`; it is never stored. Without
  a key nothing is stored. Tokens are never sent to a browser (the form field is
  write-only), never logged, and never included in backups, copies or
  checkpoints. Deleting the campaign or disconnecting deletes the token.
- A campaign can only connect to the origins the operator lists in
  `scrying_glass.connection_origins`, so a DM cannot make the server contact
  other addresses.
- The optional server-wide account's password should come from an environment
  variable.
- For both, the browser never receives credentials, TLS certificates are
  verified, redirects and proxy settings from the environment are ignored,
  responses are limited to 2 MiB, and error messages never include upstream
  response bodies.

## Responses

DM data and player images are sent with `Cache-Control: no-store`. The map
storage directory is never served statically.
