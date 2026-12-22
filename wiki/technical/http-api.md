# HTTP API

Both portals are server-rendered HTML applications with a JSON API used by
their own pages. The API is not a stable public interface, but it is described
here for operators, integrators and developers.

General rules:

- Authentication is the portal's session cookie. Unauthenticated HTML requests
  are redirected to `/login`; JSON requests get 401.
- Every POST, PUT and DELETE needs the CSRF token (`X-CSRF-Token` header or
  `csrf_token` form field).
- Admin routes check campaign management rights for the campaign the object
  belongs to; viewer routes check that the user may view the campaign (404
  otherwise).
- Requests that depend on map geometry carry the versions and `cache_token` the
  client saw; a stale request gets 409.
- DM data and player images are sent with `Cache-Control: no-store`.

## Both portals

| Method and path | Purpose |
|---|---|
| `GET /login`, `POST /login` | Sign-in page and form (same-origin check, throttling) |
| `POST /logout` | Sign out |
| `GET /account`, `POST /account` | Display name and password |
| `GET /healthz` | `{"ok": true, "entry": "admin" \| "viewer", "version": "…"}` |
| `/static/…` | Scripts, styles and images |

## Viewer portal (5100)

| Method and path | Purpose |
|---|---|
| `GET /` | Campaign picker; redirects when there is only one campaign (`?pick=1` always lists) |
| `GET /c/{campaign_id}` | Player display page |
| `GET /api/c/{campaign_id}/state` | The map this player's screen shows: name, size, version, revealed bounds, image URL; or, with no map, `"map": null` and `"blank": {"version", "background_url"}`. A member of a party of a split campaign gets that party's map and fog (`"party"`: its name; the version ends in `@p<party>`); everyone else the shared screen |
| `GET /api/c/{campaign_id}/background?v=` | The campaign background for the blank screen, scaled and encoded like the player image (400 for a stale `v`, 404 when none is set) |
| `GET /api/c/{campaign_id}/image?v=` | The fogged player image for that version. When only the fog has moved on since `v` (same map, artwork, walls and screen), the current fog is rendered and sent, with its version in `X-Display-Version`; any other change, also during rendering, is refused with 400 |
| `GET /api/c/{campaign_id}/area-bounds?x=&y=&v=` | Bounds of the revealed area at a point (for room zoom), or none |
| `WS /ws/c/{campaign_id}` | Live updates |

WebSocket messages from the server: `{"type": "refresh", "reason": …}`,
`{"type": "viewer-zoom", "command_id", "version", "point": {"x", "y"}}` and
`{"type": "pong"}`. The client sends `ping` and display status reports
(`{"type": "viewer-status", "state", "version"}`). Close codes: 4401 (not signed
in), 4403 (password change pending or session revoked), 4404 (no access).

## Admin portal (5000): pages and forms

| Method and path | Purpose |
|---|---|
| `GET /` | Campaigns |
| `POST /campaigns` | Create a campaign |
| `GET /campaigns/{id}` | Campaign page |
| `POST /campaigns/{id}/update`, `/delete` | Settings, deletion (name confirmation) |
| `POST /campaigns/{id}/background`, `/background/delete` | Upload or replace (`image`), remove the blank screen background |
| `GET /campaigns/{id}/background` | DM preview of the background exactly as players receive it |
| `POST /campaigns/{id}/scrying-glass/connect` | Connect with a campaign token (`origin`, `token`); also replaces the token |
| `POST /campaigns/{id}/scrying-glass/test`, `/scrying-glass/disconnect` | Check the stored token; delete it |
| `POST /campaigns/{id}/active` | Show a map (`map_id`, `fog_action` restore or reset) or blank |
| `POST /campaigns/{id}/viewers/add`, `/viewers/create`, `/viewers/{user_id}/remove` | Viewer assignment |
| `POST /campaigns/{id}/maps` | Import a map (image, optional walls, name) |
| `POST /maps/{id}/rename`, `/move`, `/image`, `/delete`, `/duplicate` | Map management |
| `POST /campaigns/{id}/duplicate` | Clean campaign copy |
| `POST /campaigns/{id}/backup` | Download a campaign backup ZIP |
| `POST /campaigns/{id}/restore/inspect`, `/restore` | Inspect and restore a backup |
| `POST /campaigns/restore` | Multipart `backup` and optional `name`: restore a backup into a new campaign owned by the user (admin or superadmin) |
| `GET /campaigns/{id}/recovery/{name}` | Download a retained recovery backup |
| `GET /campaigns/{id}/readiness`, `/readiness/maps/{map_id}` | Readiness report and inspection |
| `GET /campaigns/{id}/search`, `/inspect/maps/{map_id}` | Search page and DM inspection |
| `GET /campaigns/{id}/checkpoints[/{checkpoint_id}]` | Checkpoint list and restore preview |
| `POST /campaigns/{id}/checkpoints`, `/{checkpoint_id}/restore`, `/{checkpoint_id}/delete` | Save, restore, delete; save and restore take `scrying_glass=1` to pair with Scrying Glass (restore also `sg_revision` from the preview) |
| `GET /maps/{id}` | Fog editor |
| `GET /maps/{id}/walls` | Wall editor |
| `GET /maps/{id}/room-note-recovery` | Retained notes workspace |
| `GET /users`, `POST /users`, `POST /users/{id}/update`, `/password`, `/delete` | User management (superadmin) |

## Admin portal: JSON API

### Map state and display

| Method and path | Purpose |
|---|---|
| `GET /api/maps/{id}` | Editor payload: size, versions, alignment, walls, wall types, arrows, passages, active state, and `parties` (null, or the active party and each party's slot, name, colour, settings and location on this map), `freehand` (one `[x, y]` point per free-hand area), and `freehand_state` (`active`: the active party's point when it is in a free-hand area, else null; `any`: whether any party on this map, or the group when not split, is in one) |
| `GET /api/maps/{id}/image` | Original artwork |
| `GET /api/maps/{id}/fog.png` | DM fog mask (every party together) |
| `GET /api/maps/{id}/labyrinth.png` | DM tint of areas seen before in labyrinth mode (transparent otherwise) |
| `GET /api/maps/{id}/freehand.png` | DM hatching of the free-hand areas (transparent elsewhere); the editor also reads its alpha to tell whether a point is in one |
| `POST /api/maps/{id}/labyrinth` | `{enabled, size (1–99), explored, seen ("hide" or "reveal")}`: labyrinth mode; off appends plain hides so the map stays as it is, and with `seen: "reveal"` reveals the areas seen before; returns the map with `reverted_rooms` |
| `GET /api/maps/{id}/door-arrows.png` | DM arrow overlay |
| `GET /api/maps/{id}/viewer-preview` | The exact player image (the active party's; `?party=` another party's) |
| `GET /api/maps/{id}/display-options` | Whether showing this map needs the Restore / Reset choice |
| `POST /api/campaigns/{id}/active` | Show or blank (JSON variant) |
| `GET /api/campaigns/{id}/viewer-status` | Synchronization status of connected player screens |
| `GET /api/campaigns/{id}/search?q=&kind=` | Search results |

### Fog, doors and camera

| Method and path | Purpose |
|---|---|
| `POST /api/maps/{id}/reveal`, `/hide` | Fog operation at `{x, y}` |
| `POST /api/maps/{id}/reveal-all`, `/reset`, `/undo` | Whole-map operations; for the active party, `?scope=all` (reveal all and reset) for every party. Undo removes one step, so one eraser stroke |
| `POST /api/maps/{id}/freehand-areas/toggle` | `{x, y}`: the area there becomes a free-hand area, or an ordinary one again; returns the map with `marked` |
| `POST /api/maps/{id}/strokes` | `{op ("erase" or "paint"), shape ("circle", "square", "area" with one point: the whole area, to uncover or cover, or "all" with paint), size (4–2000), points ([[x, y], ...], 1–5000), stroke_id?, done (default true), scope ("party" or "all")}`: an eraser stroke for the active party. The first point must be in a free-hand area (not for `all`). Without `stroke_id` it adds a step; with it, it replaces the points of that step, which must still be the map's newest step with the same op and first point (Ctrl live strokes). With `done: false` it answers `{stroke_id, fog_version}` only; otherwise the map with `stroke_id`. Players are notified either way |
| `POST /api/maps/{id}/parties/split` | `{name?}`: split the party (the first split makes two parties); returns the map |
| `POST /api/maps/{id}/parties/merge` | `{party, into}`: `party` joins `into` |
| `POST /api/maps/{id}/parties/active` | `{party}`: the active party |
| `POST /api/maps/{id}/parties/{party}` | `{name, labyrinth_size}` (null: the map's setting) |
| `POST /api/maps/{id}/parties/shared` | `{blank}`: while split, the shared screen shows only the background |
| `POST /api/maps/{id}/parties/{party}/members` | `{user_ids, scribe_ids}`: the campaign players who see this party's screen, and which of them are its scribes |
| `POST /api/maps/{id}/parties/{party}/move` | `{x, y}`: the area there becomes the party's location (a reveal for that party) |
| `POST /api/maps/{id}/door-arrows` | Arrow colours and visibility flags |
| `POST /api/maps/{id}/door-arrows/reveal` | Reveal through an arrow |
| `POST /api/maps/{id}/door-action` | Lock, unlock or discover a door or portal entry |
| `POST /api/maps/{id}/viewer-zoom` | Send a zoom command to the player screens |

### Walls

| Method and path | Purpose |
|---|---|
| `POST /api/maps/{id}/walls` | Import a wall file onto the map |
| `POST /api/maps/{id}/walls/inspect` | List the wall sets in a file |
| `DELETE /api/maps/{id}/walls` | Remove all walls |
| `POST /api/maps/{id}/calibration` | Save the alignment |
| `POST /api/maps/{id}/wall-types` | `{"disabled_wall_types": [...]}` |
| `GET /api/campaigns/{id}/wall-sources`, `POST` | List or save wall sources |
| `DELETE /api/campaigns/{id}/wall-sources/{source_id}` | Delete a source |
| `GET /api/maps/{id}/wall-sources/{source_id}` | Wall sets of a source for this map |
| `POST /api/maps/{id}/walls/from-source` | Apply a wall set (`source_id`, `scene_index`, `use_scene_calibration`) |
| `GET /api/maps/{id}/wall-editor`, `POST` | Wall editor state; save the draft as a wall set |
| `POST /api/maps/{id}/wall-editor/export` | Download the draft as UVTT |
| `GET /api/maps/{id}/walls.uvtt` | Download the saved walls as UVTT |

### Map passages

| Method and path | Purpose |
|---|---|
| `GET /api/campaigns/{id}/transitions` | All endpoints of the campaign |
| `POST /api/campaigns/{id}/transitions` | Create an endpoint |
| `POST /api/campaigns/{id}/transitions/{endpoint_id}` | Save its configuration |
| `DELETE /api/campaigns/{id}/transitions/{endpoint_id}` | Delete it |
| `POST /api/campaigns/{id}/transitions/{endpoint_id}/runtime` | Save its session state |
| `GET /api/campaigns/{id}/transitions/{endpoint_id}/preview` | Travel preview |
| `POST /api/campaigns/{id}/travel` | Travel (idempotent by request id) |
| `POST /api/maps/{id}/transitions/reset` | Reset session states on a map |
| `POST /api/maps/{id}/transition-markers` | Player marker and label flags |

### Room notes

| Method and path | Purpose |
|---|---|
| `POST /api/maps/{id}/room-at` | The room at a point, with its saved name and notes |
| `GET /api/maps/{id}/room-notes`, `POST` | List or save room notes |
| `POST /api/maps/{id}/room-name-overlay` | Named / unnamed / battle-setup area overlay (PNG and counts) |
| `POST /api/maps/{id}/room-edit-overlay` | Highlight of the room being edited |
| `GET /api/maps/{id}/room-note-library` | Imported library with assignment status |
| `POST /api/maps/{id}/room-note-library/import` | Import a Markdown file |
| `POST /api/maps/{id}/room-note-library/{entry_id}/unassign` | Unassign from rooms |
| `DELETE /api/maps/{id}/room-note-library/{entry_id}` | Delete an unassigned entry |
| `POST /api/maps/{id}/room-list` | Named rooms with Scrying Glass setup matches |
| `GET /api/maps/{id}/room-export.md` | Markdown export |
| `POST /api/maps/{id}/room-export.md` | Markdown export with monster tables per battle setup and encounter history (form, CSRF; campaign token connection; at most 100 setups) |
| `GET /api/maps/{id}/room-note-archives` | Retained notes |
| `POST /api/maps/{id}/room-note-archives/{archive_id}/recover` | Recover a retained note onto a room |
| `POST /api/maps/{id}/scrying-glass/access`, `/check` | Scrying Glass availability and setup lookup; `/check` adds `can_create` |
| `POST /api/maps/{id}/scrying-glass/monsters` | `{x, y, area_key, revision}`: monster lists of the room's matching setups (at most 8; `more`), `refresh_seconds` when one is live; `enabled: false` without a campaign token |
| `POST /api/maps/{id}/scrying-glass/history` | `{x, y, area_key, revision}`: the room's battles (newest 20, `total`, `complete`, `notes`) and its `cleared`, `dismissed`, `running`, `latest_battle_id`; `enabled: false` without a campaign token |
| `POST /api/maps/{id}/scrying-glass/cleared` | Room plus `battle_id` (the latest) and `show`: remove (`false`) or restore (`true`) the cleared marker |
| `POST /api/maps/{id}/scrying-glass/changes` | Setup-change `version` of the linked campaign from Scrying Glass's event feed (polled every `retry_after_seconds`, 15); `enabled: false` when not connected with a campaign token |
| `POST /api/maps/{id}/scrying-glass/create-setup` | `{x, y, area_key, revision}` of a named room: create its empty setup in the linked campaign (write token); `{created, setup_name, message}` |

### Double reveal

All under `/api/maps/{id}/double-reveal`:

| Method and path | Purpose |
|---|---|
| `GET …` | Configuration and room states |
| `POST …/image` | Upload the alternate image |
| `GET …/artwork` | Preview initial or true artwork |
| `GET …/room`, `GET …/room-mask` | Room at a point and its highlight |
| `POST …/room`, `DELETE …/rooms/{area_key}` | Configure or remove a room |
| `POST …/appearance` | Show true or initial appearance |
| `POST …/undo` | Undo the last appearance change |
| `POST …/travel` | Open the destination map |
