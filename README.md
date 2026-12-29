# Looking Glass

Looking Glass is a fog-of-war tool for tabletop role-playing battle maps. The
Dungeon Master imports map artwork and wall geometry, then reveals or hides the
rooms enclosed by those walls during play. Players watch a separate screen that
shows a live, server-rendered fogged image. The map artwork, the walls and the
DM's notes never reach the players' browsers.

- Separate admin (DM) and viewer (player) portals with role-based access.
- Several campaigns, each with several battle maps; SQLite storage and local
  image files, no other services needed.
- Foundry VTT and Universal VTT wall imports, a reusable wall-source library and
  a wall editor with UVTT export.
- One-click room reveal and hide with Undo, Reveal all and Reset.
- Doors with arrows, locked and secret doors, same-map portals, and passages
  between maps with DM-confirmed travel.
- Room names with Markdown DM notes, Markdown import and export.
- Rooms with a second, "true" appearance.
- Campaign search, readiness checks, session checkpoints, campaign backups and
  clean copies.
- Player camera that frames the revealed area, room zoom on double-click, zoom
  commands from the DM and a synchronization status for every player screen.

## Quick start

```bash
./run.sh          # Linux / macOS; run.bat or run.ps1 on Windows
```

The launcher creates a virtual environment, installs the requirements and
starts the server. Or manually, with Python 3.14 or newer:

```bash
python3.14 -m venv .venv
.venv/bin/pip install -r requirements.txt
cp config.example.yaml config.yaml    # optional
.venv/bin/python python/main.py
```

| Portal | Default address | Used by |
|---|---|---|
| Admin (DM) | `http://<host>:5000` | Superadmins and admins |
| Viewer (players) | `http://<host>:5100` | Users assigned to a campaign |

On the first start the server creates a `superadmin` account and prints its
password in the log (or uses `LG_SUPERADMIN_PASSWORD` when set). Sign in to the
admin portal, change the password, create a campaign and import a map. The
[getting started guide](wiki/user/getting-started.md) walks through a first
session.

## Command line

```bash
python python/main.py [--config PATH] serve        # default command
python python/main.py create-user NAME --role admin
python python/main.py reset-password NAME
python python/main.py list-users
```

## Documentation

The [wiki](wiki/README.md) holds the user guide and the technical documentation:

- User guide: [getting started](wiki/user/getting-started.md),
  [campaigns and maps](wiki/user/campaigns-and-maps.md),
  [walls](wiki/user/walls.md), [wall editor](wiki/user/wall-editor.md),
  [fog of war](wiki/user/fog-of-war.md),
  [doors and portals](wiki/user/doors-and-portals.md),
  [map passages](wiki/user/map-passages.md), [room notes](wiki/user/room-notes.md),
  [double reveal](wiki/user/double-reveal.md),
  [the player screen](wiki/user/player-screen.md),
  [campaign tools](wiki/user/campaign-tools.md),
  [controls reference](wiki/user/controls-reference.md),
  [roles and permissions](wiki/user/roles-and-permissions.md).
- Technical: [installation and deployment](wiki/technical/deployment.md),
  [configuration](wiki/technical/configuration.md),
  [operations](wiki/technical/operations.md),
  [architecture](wiki/technical/architecture.md),
  [data model](wiki/technical/data-model.md),
  [security](wiki/technical/security.md), [HTTP API](wiki/technical/http-api.md),
  [file formats](wiki/technical/file-formats.md),
  [testing](wiki/technical/testing.md).

[SPEC.md](SPEC.md) indexes the feature specifications: one short spec per
feature, with its rules and limits and links to the wiki.

Project records (handover notes, release notes, TODO list) are in [`docs/`](docs).

## Repository layout

```text
docs/        Project records, examples (configuration, systemd unit, demo map)
e2e/         End-to-end browser suite
python/      Application package (looking_glass), entry point and tests
static/      CSS, JavaScript and images
templates/   Shared layout, partials, login and account pages
tools/       Test runners and CI helpers
web_html/    Admin and viewer page templates
wiki/        User guide and technical documentation
```

## Tests

```bash
python3.14 -m venv .venv-test
.venv-test/bin/pip install -r requirements-dev.txt
bash runtests.sh
```

See [testing](wiki/technical/testing.md) for the browser, live, recovery and
end-to-end suites and the CI setup.

## License

See [LICENSE](LICENSE).
