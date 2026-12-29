# Looking Glass wiki

Looking Glass is a fog-of-war tool for tabletop role-playing battle maps. The
Dungeon Master (DM) prepares maps with walls in an admin portal and reveals
rooms during play; the players watch a separate screen that only ever receives
a server-rendered, fogged image.

This wiki describes how the tool works. It has two parts: a user guide for DMs
and players, and technical documentation for the people who install, operate
and develop it.

## User guide

| Page | What it covers |
|---|---|
| [Getting started](user/getting-started.md) | Portals, first sign-in, accounts, the typical preparation and play loop |
| [Campaigns and maps](user/campaigns-and-maps.md) | Campaigns, importing maps, players, ordering, copying, deleting |
| [Walls](user/walls.md) | Wall types, Foundry VTT and Universal VTT imports, saved wall sources, alignment, boundary settings |
| [Wall editor](user/wall-editor.md) | Drawing and editing walls, portals, saving wall sets and UVTT export |
| [Fog of war](user/fog-of-war.md) | Revealing and hiding rooms, Undo, Reset, showing maps to players, the player preview |
| [Doors and portals](user/doors-and-portals.md) | Door arrows, locked and secret doors, same-map portals, arrow visibility |
| [Map passages](user/map-passages.md) | Stairs, ladders and other links between maps, travel |
| [Room notes](user/room-notes.md) | Room names, Markdown notes, imports, lists and exports, retained notes, Scrying Glass lookup |
| [Double reveal](user/double-reveal.md) | Rooms with a second, "true" appearance and optional destination maps |
| [The player screen](user/player-screen.md) | What players see, camera controls, DM-controlled zoom, synchronization status |
| [Campaign tools](user/campaign-tools.md) | Search, readiness checks, session checkpoints, backup and restore, duplication |
| [Controls reference](user/controls-reference.md) | Mouse, touch and keyboard controls on every screen |
| [Roles and permissions](user/roles-and-permissions.md) | Superadmin, admin and viewer rights |

## Technical documentation

| Page | What it covers |
|---|---|
| [Installation and deployment](technical/deployment.md) | Native install with systemd, Podman, networking, reverse proxy |
| [Configuration](technical/configuration.md) | Every `config.yaml` key and environment variable |
| [Operations and maintenance](technical/operations.md) | CLI, logs, backups, upgrades, retired artwork collection |
| [Architecture](technical/architecture.md) | Process model, package layout, area detection and image rendering, live updates |
| [Data model](technical/data-model.md) | SQLite schema and file storage |
| [Security](technical/security.md) | Sessions, CSRF, login protection, revocation, what players can never receive |
| [HTTP API](technical/http-api.md) | Routes on the admin and viewer ports |
| [File formats](technical/file-formats.md) | Wall source formats, UVTT export extension, room-note Markdown, campaign backup ZIP |
| [Testing](technical/testing.md) | Test suites, local runners, CI and the end-to-end suite |

## Other documentation

[SPEC.md](../SPEC.md) indexes the feature specifications in
[`docs/spec/`](../docs/spec): one short spec per feature, with its rules and
limits, linking back to these pages.

The [`docs/`](../docs) directory holds the project's working records: handover
records, release notes, the TODO list and runbooks.
