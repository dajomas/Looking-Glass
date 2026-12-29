# SPEC-018: Configuration, deployment and operations

Looking Glass is one Python process serving both portals, with its data in
SQLite and image files and no other services.

## Behaviour

- **Requirements:** Python 3.14 or newer. Exactly one server process per data
  directory; never two installations on the same data.
- **Configuration** has three layers, later winning: built-in defaults, a YAML
  file, environment variables. The file is `--config`/`-c`, else `LG_CONFIG`,
  else `config.yaml` in the repository root if present. An explicitly chosen
  file must exist and be readable; invalid values are reported at start-up as
  one line, without a traceback, before any data is touched.
- **Keys** (defaults in `config.example.yaml`): `server` (host, ports 5000/5100,
  log level, success access log), `storage` (data directory, database, 150 MB
  uploads, 400 million pixels), `security` (12-hour sessions, secure cookies,
  initial superadmin, admins may create viewers, password length 8, 5 failures
  per 300-second window), `fog` (work bitmap 2,048, wall thickness 3, leak
  warning 0.6, doors split areas, fog colour, feathering 2, DM fog opacity 0.55),
  `viewer` (title, 4,096-pixel images, WebP/JPEG/PNG, quality 85),
  `scrying_glass` (server-wide account and per-campaign connection origins and
  key). A port on the browsers' unsafe list warns at start-up.
- **Environment variables:** `LG_HOST`, `LG_ADMIN_PORT`, `LG_VIEWER_PORT`,
  `LG_DATA_DIR`, `LG_CONFIG`, `LG_SUPERADMIN_PASSWORD`,
  `LG_SCRYING_GLASS_PASSWORD`, `LG_SECRET_KEY` (at least 32 characters),
  `FORWARDED_ALLOW_IPS`.
- **Running:** launcher scripts (`run.sh`, `run.bat`, `run.ps1`) create `.venv`,
  install requirements when changed (`--install`, `--no-install`) and start the
  server. The production layout keeps code in `/opt/looking-glass`, configuration
  in `/etc/looking-glass/config.yaml` and data in `/var/lib/looking-glass`, run
  by systemd as a service account; Podman is supported. Reverse proxy (nginx)
  and direct LAN access are documented.
- **Command line:** `serve` (default), `create-user`, `reset-password`,
  `list-users`; pass the installation's configuration to maintenance commands.
- **Health:** `GET /healthz` on either port returns `ok`, the portal and the
  version.
- **Logs:** time, level, source (`looking_glass`, `uvicorn`, `uvicorn.access`)
  and message; requests with status 400 or higher always, successful ones only
  with `server.access_log_success`.
- **Backups of the installation:** the data directory (database, `maps/`,
  regenerable `cache/`, `recovery/`), the configuration, and the Scrying Glass
  encryption key kept separately. Offline copy, or SQLite's backup command plus
  `maps/` online.
- **Upgrades:** the schema upgrades automatically at start-up, one transaction
  per step; a failed step leaves the database at the last completed step and
  the server does not start. Going back means restoring the backup.
- **Retired artwork:** replaced or deleted images are registered as retired and
  removed only by an explicit offline collection
  (`looking_glass.services.image_retirement --confirm-stopped`), guarded by a
  shared/exclusive lock against a running server.
- **Render cache:** player images, DM overlays and arrow images are rendered on
  demand into `cache/`, keyed by map, image identity and wall and fog versions;
  it can be deleted while the server is stopped.
- Changing `fog.work_max_dim`, `fog.wall_thickness` or the image changes room
  shapes, which detaches room notes and makes older checkpoints incompatible.

## Sources

- [Configuration](../../wiki/technical/configuration.md)
- [Installation and deployment](../../wiki/technical/deployment.md)
- [Operations and maintenance](../../wiki/technical/operations.md)
- [Architecture](../../wiki/technical/architecture.md), [Data model](../../wiki/technical/data-model.md), [HTTP API](../../wiki/technical/http-api.md), [File formats](../../wiki/technical/file-formats.md)
