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

Optional read-only lookup of battle setups in a
[Scrying Glass](../user/room-notes.md#scrying-glass-setup-lookup) server.

| Key | Default | Meaning |
|---|---|---|
| `enabled` | `false` | Turn the lookup on |
| `base_url` | `""` | Scrying Glass admin origin, such as `https://scrying.example.net:8443` (no path, query or credentials) |
| `username` | `""` | Scrying Glass account: an admin assigned to the matching campaigns (preferred) or a superadmin |
| `password` | `""` | Password; prefer the environment variable |
| `password_env` | `LG_SCRYING_GLASS_PASSWORD` | Environment variable holding the password; it wins over `password` |
| `timeout_seconds` | `5` | Per-request timeout, 1 to 30 |

When enabled, an invalid configuration stops start-up. TLS certificates are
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
