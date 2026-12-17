# Configuration

Settings come from three layers; later layers win:

1. built-in defaults,
2. a YAML file,
3. environment variables.

## Choosing the file

| Selector | Effect |
|---|---|
| `python/main.py --config <path>` (or `-c`) | Use this file |
| `LG_CONFIG=<path>` | Use this file when `--config` is not given |
| neither | Use `config.yaml` in the repository root if it exists, otherwise only defaults and environment |

An explicitly chosen file must exist and be readable; otherwise the program
stops with an error before touching any data. An empty path is rejected. Every
key is optional. `config.example.yaml` lists all keys with their defaults, and
`docs/examples/config.production.yaml` is a starting point for a production
installation.

Invalid values are reported at start-up without a traceback: a section that is
not a mapping, a fog colour that is not `#rgb`/`#rrggbb`, a non-boolean
`access_log_success`, or an invalid enabled Scrying Glass configuration.

## Environment variables

| Variable | Overrides |
|---|---|
| `LG_HOST` | `server.host` |
| `LG_ADMIN_PORT` | `server.admin_port` |
| `LG_VIEWER_PORT` | `server.viewer_port` |
| `LG_DATA_DIR` | `storage.data_dir` |
| `LG_CONFIG` | Path of the YAML file |
| `LG_SUPERADMIN_PASSWORD` | Password of the initial superadmin, used only when the database has no superadmin yet |
| `LG_SCRYING_GLASS_PASSWORD` | Scrying Glass password (name configurable with `scrying_glass.password_env`) |
| `LG_SECRET_KEY` | Encryption key for Scrying Glass campaign tokens, at least 32 characters (name configurable with `scrying_glass.secret_key_env`) |
| `FORWARDED_ALLOW_IPS` | Uvicorn: proxy addresses whose `X-Forwarded-*` headers are trusted (default `127.0.0.1`) |

## Keys

### server

| Key | Default | Meaning |
|---|---|---|
| `host` | `0.0.0.0` | Listening address for both portals |
| `admin_port` | `5000` | Admin (DM) portal |
| `viewer_port` | `5100` | Viewer (player) portal |
| `log_level` | `info` | Uvicorn and application log level |
| `access_log_success` | `false` | Also log successful requests (status 1xx–3xx); requests with status 400 or higher are always logged |

A port on the browsers' "unsafe port" list (for example 6000) produces a
warning at start-up, because Chrome and Firefox refuse to open it.

### storage

| Key | Default | Meaning |
|---|---|---|
| `data_dir` | `data` | Data directory; relative paths are relative to the repository root |
| `database` | `looking_glass.db` | SQLite file; relative paths are relative to `data_dir` |
| `max_upload_mb` | `150` | Maximum size of one upload; also limits unpacked campaign backups |
| `max_image_pixels` | `400000000` | Maximum decoded image size (protection against decompression bombs) |

The data directory holds the database, `maps/` (artwork) and `cache/` (rendered
images).

### security

| Key | Default | Meaning |
|---|---|---|
| `session_hours` | `12` | Session lifetime |
| `secure_cookies` | `false` | Mark cookies Secure; set to `true` behind HTTPS |
| `initial_superadmin` | `superadmin` | User name of the account created on first start |
| `admins_can_create_viewers` | `true` | Admins may create viewer accounts from a campaign page |
| `min_password_length` | `8` | Minimum password length |
| `login_max_failures` | `5` | Failed sign-ins per address and user name before a lockout |
| `login_lockout_seconds` | `300` | Length of the lockout window |

### fog

| Key | Default | Meaning |
|---|---|---|
| `work_max_dim` | `2048` | Longest side of the internal bitmap used to find areas. Larger is more precise and slower |
| `wall_thickness` | `3` | Wall line thickness in work pixels; closes small gaps between wall ends |
| `leak_warn_fraction` | `0.6` | Warn when one click reveals more than this share of the map |
| `doors_block` | `true` | Default **Doors split areas** for new maps |
| `fog_color` | `"#000000"` | Fog colour of the player image. Quote it: `#` starts a YAML comment |
| `feather_px` | `2` | Soft fog edge on the player image (pixels) |
| `admin_fog_opacity` | `0.55` | Initial fog opacity in the DM view |

Changing `work_max_dim`, `wall_thickness` or the image changes the detected
room shapes, which detaches room notes and makes older session checkpoints
incompatible.

### viewer

| Key | Default | Meaning |
|---|---|---|
| `title` | `Looking Glass` | Application name in page titles and headers |
| `max_image_dim` | `4096` | Longest side of the player image |
| `image_format` | `webp` | Player image format: `webp`, `jpeg` or `png` |
| `image_quality` | `85` | Quality for WebP and JPEG |

### scrying_glass

Optional connection to a [Scrying Glass](../user/room-notes.md#scrying-glass-setup-lookup)
server, used to find the battle setups that belong to rooms. There are two
ways to connect, which can be combined:

- **Per campaign, with a campaign token** (recommended). The DM pastes a token
  created in Scrying Glass into the campaign settings
  ([Campaigns and maps](../user/campaigns-and-maps.md#scrying-glass-connection)).
  The operator allows the server addresses (`connection_origins`) and provides
  the encryption key. This needs a Scrying Glass version with integration
  tokens (integration API v1); use its admin address (port 3000 by default).
- **One server-wide account** (`enabled`, `base_url`, `username`, password),
  used for campaigns without a token. Campaigns are then matched by exact name.

`enabled` only switches the server-wide account on. For per-campaign
connections alone, leave `enabled: false` and set `connection_origins` and the
key:

```yaml
scrying_glass:
  enabled: false
  connection_origins:
    - "http://localhost:3000"
```

With `enabled: true`, `base_url`, `username` and a password are required;
otherwise start-up stops with a configuration error that says so.

When a campaign has a token, its connection is used and the server-wide account
is ignored for that campaign.

| Key | Default | Meaning |
|---|---|---|
| `enabled` | `false` | Turn the server-wide account on (not needed for per-campaign connections) |
| `base_url` | `""` | Scrying Glass admin origin, such as `https://scrying.example.net:8443` (no path, query or credentials) |
| `username` | `""` | Scrying Glass account: an admin assigned to the matching campaigns (preferred) or a superadmin |
| `password` | `""` | Password; prefer the environment variable |
| `password_env` | `LG_SCRYING_GLASS_PASSWORD` | Environment variable holding the password; it wins over `password` |
| `timeout_seconds` | `5` | Per-request timeout, 1 to 30 (both ways of connecting) |
| `connection_origins` | `[]` | Scrying Glass admin origins that campaigns may connect to, such as `["https://scrying.example.net:8443"]`. Empty: connecting campaigns is not available |
| `secret_key_env` | `LG_SECRET_KEY` | Environment variable holding the key that encrypts stored campaign tokens |

`connection_origins` is always validated; an invalid entry stops start-up. The
key must be a random string of at least 32 characters (for example the output
of `openssl rand -base64 48`). It is never stored by Looking Glass. See
[Scrying Glass connections](deployment.md#scrying-glass-connections) for how to
provide it with systemd, the launcher scripts, Windows and Podman. Without it,
campaigns cannot be connected. If it changes, stored tokens can no longer be
decrypted: each campaign shows the error and must be connected again with a new
token.

When enabled, an invalid server-wide account configuration stops start-up.
All Scrying Glass configuration errors are reported in one line, without a
traceback, before anything is written. TLS certificates are
always verified, redirects and environment proxies are not used, and catalog
responses are limited to 2 MiB. Plain HTTP sends the password unencrypted and
is only suitable on a trusted network. The browser never receives the
credentials.

## Example

```yaml
server:
  host: 127.0.0.1
storage:
  data_dir: /var/lib/looking-glass
security:
  secure_cookies: true
  session_hours: 8
fog:
  fog_color: "#101018"
viewer:
  title: Thursday Night Dungeon
  image_format: jpeg
```
