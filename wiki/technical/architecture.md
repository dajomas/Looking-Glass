# Architecture

## Process model

`python/main.py` calls `looking_glass.cli`, whose `serve` command runs two
Uvicorn servers in one asyncio event loop:

```text
                 ┌────────────── one Python process ──────────────┐
 DM browser ───► │ :5000  admin FastAPI app  ─┐                   │
                 │                            ├─ AppContext ──────┼─► SQLite database
 Player screen ─►│ :5100  viewer FastAPI app ─┘  (settings, db,   │   map artwork (maps/)
       ▲         │                               fog, hub,        │   render cache (cache/)
       └── WS ───┤ EventHub: admin change → viewer WebSockets     │
                 └────────────────────────────────────────────────┘
```

Both applications share one `AppContext` (settings, database helper, fog
engine, event hub, login throttle), so an admin action reaches the connected
player screens directly, without a message broker. Ctrl+C and SIGTERM stop both
servers. Heavy image work runs in worker threads (`asyncio.to_thread`) behind
per-map locks, so the event loop stays responsive.

On POSIX, the CLI holds a shared file lock on the map storage for the lifetime
of the server, which the offline artwork collector checks
([Operations](operations.md#retired-artwork)).

## Package layout

All code is in `python/looking_glass/`. Dependencies point one way:
`web → services / repositories → db / rbac`. Services take plain data (no
database connections, no FastAPI), which keeps them easy to test.

| Module | Responsibility |
|---|---|
| `cli.py`, `server.py`, `__main__.py` | Entry points; `server.build()` creates the two Uvicorn servers |
| `config.py` | Defaults, YAML and environment, validation |
| `db.py` | SQLite connections (one per unit of work, WAL mode, foreign keys) and the ordered schema steps |
| `migration_hooks.py` | Python data conversions that run as part of schema steps |
| `rbac.py` | Roles and every permission decision |
| `security.py` | Password hashing (scrypt), session tokens, login throttle |
| `bootstrap.py` | Creates the first superadmin |
| `access_logging.py` | Filters successful requests from the access log |
| `repositories/` | SQL for users, sessions, campaigns, maps, walls, fog operations and wall sources |
| `services/fog.py` | Area detection, fog masks, rendering of the player image, DM overlays and arrows |
| `services/foundry_import.py`, `uvtt_export.py`, `pack_images.py` | Wall-file parsing, UVTT export, artwork in packs |
| `services/wall_model.py`, `wall_types.py`, `wall_type_settings.py` | Wall data classes, types, per-map enabled types |
| `services/door_*.py`, `passages.py`, `portal_presentation.py`, `arrow_visibility.py` | Doors, portals, arrows and their runtime state |
| `services/map_transitions.py` | Cross-map passages and travel |
| `services/map_display.py`, `restore_options.py` | Showing maps, restoring or resetting saved reveals |
| `services/room_notes.py`, `room_note_import.py`, `room_note_recovery.py`, `room_overview.py` | Room notes, Markdown import, retained notes, list and export |
| `services/double_reveal.py` | Alternate artwork per room |
| `services/campaign_backup.py`, `backup_room_notes.py`, `duplication.py` | Campaign ZIP backup and restore, clean copies |
| `services/campaign_background.py` | Blank screen background: set, remove, display version |
| `services/session_checkpoints.py` | Named play-state checkpoints |
| `services/campaign_readiness.py`, `campaign_search.py` | Readiness check, search |
| `services/viewer_area.py`, `reveal_bounds.py`, `revealed_regions.py` | Room bounds for player camera framing and zoom |
| `services/viewer_sync.py` | Player screen synchronization status |
| `services/events.py` | In-process WebSocket publish/subscribe hub |
| `services/images.py`, `image_retirement.py` | Image validation and storage; retired artwork collection |
| `services/scrying_glass*.py` | Scrying Glass clients (server-wide account, per-campaign tokens), caches and name matching |
| `services/secret_box.py` | Encryption of stored campaign tokens |
| `web/app_factory.py` | Builds the admin and viewer applications |
| `web/context.py` | `AppContext` |
| `web/deps.py`, `access.py`, `login_origin.py` | Session and CSRF dependencies, load-and-authorise helpers, login origin check |
| `web/auth_routes.py` | Login, logout and account pages (both ports) |
| `web/templating.py`, `errors.py` | Jinja2 environment, error pages |
| `web/admin/` | Admin pages, form handlers and the JSON API |
| `web/viewer/` | Campaign picker, display page, state and image API, WebSocket |

Front-end code is plain JavaScript in `static/js/` (no build step), styles in
`static/css/`. Templates: `web_html/` holds the admin and viewer pages,
`templates/` the shared base layout, partials, login and account pages. Jinja2
looks in `web_html/` first, then `templates/`.

## How areas are found

1. Walls are stored as imported (source coordinates). The map's alignment
   converts them to image pixels: `image = (wall − offset) × scale`.
2. `FogEngine.build_area_map` draws every blocking wall as a thick line
   (`fog.wall_thickness`) on a "work" bitmap whose longest side is at most
   `fog.work_max_dim`. Doors count as blocking only when the map's **Doors
   split areas** is on; ethereal walls and types disabled for the map never
   block. Locks and discovery do not change which walls block, so a lock change
   never changes the rooms.
3. The open pixels are split into 4-connected components with
   `scipy.ndimage.label`. Each component is one area.
4. Fog is stored as an ordered list of operations (`reveal`/`hide` at a point,
   `reveal_all`, `hide_all`) in `fog_ops`. Replaying them gives the set of
   revealed area labels. Undo removes the last operation.

Area maps are cached per map and walls version, masks per map and fog version,
in in-memory LRU caches.

## The fog mask and the player image

The revealed mask is the union of the revealed areas, extended into their
walls so room edges are visible. Wall pixels between a revealed and a hidden
area are kept only when they are nearer to the revealed room, so a shared wall
or doorway never shows a sliver of the hidden side.

The player image is composed from:

1. the map artwork, with [double-reveal](../user/double-reveal.md) rooms
   replaced by their alternate artwork,
2. scaled to `viewer.max_image_dim`,
3. covered with `fog.fog_color` outside the mask, with the edge feathered
   inward (`fog.feather_px`) so blurring never uncovers hidden pixels,
4. door and portal arrows that players may see, and discovered passage
   markers with labels, clipped to the revealed area,
5. encoded as WebP, JPEG or PNG.

The result is cached on disk as
`cache/viewer_<map>_<image identity>_<walls version>_<fog version>.<ext>`.
Responses are sent with `Cache-Control: no-store` after access checks; the bytes
are read under the map lock so a concurrent change cannot delete them midway.

The DM editor gets the original artwork plus separate overlays: a fog mask
PNG, an arrow PNG and the wall geometry as JSON.

## Versions and live updates

Each map has a `walls_version`, a `fog_version` and a `cache_token` (which
changes when the artwork is replaced or the map is recreated). Every change
that affects the player image bumps a version, invalidates the cache and
publishes `{"type": "refresh"}` to the campaign's WebSocket subscribers via the
`EventHub`.

A player screen:

1. fetches `GET /api/c/{id}/state` (map name, size, version, revealed bounds,
   image URL; or no map, with the blank screen's version and background URL),
2. downloads the versioned image URL and decodes it,
3. frames the revealed bounds,
4. reports what it displays over the WebSocket (for the
   [synchronization status](../user/player-screen.md#synchronization-status)),
5. repeats on every `refresh` message, and every 40 seconds as a fallback.

The socket also carries `viewer-zoom` commands from the DM's double-click, which
each screen validates by requesting the room bounds
(`GET /api/c/{id}/area-bounds`) for the current map version. Pings every 25
seconds keep the connection alive. The server re-checks the session, account
and campaign access before delivering events and at least every 15 seconds;
revoked sockets are closed with a 44xx close code.

The DM editor polls `GET /api/maps/{id}` every 15 seconds and compares versions
(including `room_notes_version`) to pick up changes from other tabs.

## Concurrency and consistency

- One database connection per unit of work; writes that touch several tables
  run in one transaction (often `BEGIN IMMEDIATE`).
- Admin requests that act on a map's current geometry carry the versions and
  cache token the client saw; stale requests are refused with 409.
- Map *incarnation* tokens make sure that a deleted and recreated map with a
  reused id is never mistaken for the old one.
- Travel and checkpoint restores are idempotent by request id or preview token.
- New files created during a failed operation are removed after the rollback;
  replaced files are retired, not deleted ([Operations](operations.md#retired-artwork)).
