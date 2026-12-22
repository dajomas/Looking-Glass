# Data model

## Storage

| Location | Content |
|---|---|
| `<data_dir>/looking_glass.db` | SQLite database (WAL mode, foreign keys on) |
| `<data_dir>/maps/` | Map artwork, alternate artwork and campaign backgrounds as PNG files, plus the storage lock file |
| `<data_dir>/cache/` | Rendered player images, DM overlays and arrow images (disposable) |
| `<data_dir>/recovery/` | Recovery backups saved before each campaign restore (kept until removed by hand) |

The database schema has 23 steps. The current step is recorded in the
`schema_version` table; start-up applies any missing steps in order.

Images are stored under generated file names. The `maps/` directory must never
be served directly: artwork is only delivered through authorised routes.

## Tables

### Accounts

| Table | Content |
|---|---|
| `users` | User name, display name, scrypt password hash, role (`superadmin`, `admin`, `viewer`), active flag, must-change-password flag, creator |
| `sessions` | SHA-256 hash of the session token, user, portal (`admin` or `viewer`), CSRF token, expiry |

### Campaigns

| Table | Content |
|---|---|
| `campaigns` | Name, description, owner, active map (null for the blank screen), `session_version`, `active_party` (null until the party splits), `next_party` (the next party number; numbers are never reused) and `shared_blank` (while split, the shared screen shows only the background), the blank screen background (`background_file`, `background_width`, `background_height`, `background_version`), and `scrying_glass_hint` (where a restored or copied campaign's original was linked, without a token) |
| `campaign_viewers` | Users assigned to a campaign |
| `campaign_parties` | Split party: party number, colour slot (1–3, unique), name (1–40 characters), `labyrinth_size` (null: the map's setting; `labyrinth_explored` is no longer used: scribes decide a party's dimmed areas), and `map_id`, the party's current map (null: none). A trigger keeps the active party on `campaigns.active_map_id`, so whatever moves the shared screen moves the active party |
| `campaign_party_members` | Which campaign players see which party's screen (one party per player; removed with the party or the player's access) and `is_scribe`: whether they keep notes for it |
| `campaign_checkpoints` | Named and automatic session checkpoints: name, notes, creator, serialized play state |
| `scrying_glass_checkpoint_pairs` | A session checkpoint's paired Scrying Glass checkpoint: Scrying Glass campaign and checkpoint ID, its time and setup, whether a battle ran; removed with the checkpoint |
| `wall_sources` | Saved wall files per campaign: file name, SHA-256, raw bytes, scene count |
| `scrying_glass_connections` | One per connected campaign: Scrying Glass origin, encrypted token, linked campaign ID and name, token name, scopes, expiry, who connected it and when, last check status and message |
| `scrying_glass_cleared_dismissals` | A room's removed "cleared" marker: campaign, room setup slug, the Scrying Glass battle it was removed for, who and when. Cleared state itself is never stored; not in backups or copies |

### Maps

`maps` holds, per map: campaign, name, order, artwork file and size, alignment
(`wall_offset_x/y`, `wall_scale_x/y`), `doors_block`, the walls source
description, `walls_version`, `fog_version`, `cache_token` (incarnation and
artwork identity), arrow colours and visibility flags (admin, viewer, viewer
portal and secret exceptions), passage marker and label flags,
`room_notes_version`, and labyrinth mode (`labyrinth_enabled`,
`labyrinth_size`, `labyrinth_explored`).

| Table | Content |
|---|---|
| `walls` | Segments in source coordinates: `x1, y1, x2, y2`, `kind`, `blocks`, and `passage` (JSON with the portal or secret-door design) |
| `map_wall_type_settings` | Wall types disabled for area calculation |
| `fog_ops` | Ordered fog operations: `reveal`, `hide` (with point), `reveal_all`, `hide_all`, `split`, `merge`, `scribe`, `erase`, `paint`; author and time; `party` (null: everyone), `source`, `scribe` and `stroke`. An `erase` or `paint` step is an eraser stroke in a free-hand area; `stroke` holds it as JSON (`{"shape": "circle"\|"square"\|"area"\|"all", "size": pixels, "points": [[x, y], ...]}` in map pixels, at most 5000 points; `x`, `y` of the step is its first point). Only stroke steps have a `stroke`. A `split` gives `party` a copy of `source`'s fog (null: the group's); a `merge` unites `source` into `party`; a `scribe` step says player `scribe` keeps notes with `party` from now on (null: with none), having been with `source`. Splits, merges and scribe steps are written into every map of the campaign. The replay keeps one fog per party; in labyrinth mode each keeps only its last N distinct revealed areas visible (its own N, else the map's). It also keeps each scribe's notes: everything their party had seen when they joined it, and what it sees since; a player with no scribe step on a map has been with their current party from the start. While the campaign is split, a party's areas seen before are its current scribes' notes Each party also keeps its strokes in order; a join keeps the strokes of both, `hide_all` forgets them and `reveal_all` adds an erase stroke over everything. Each stroke is clipped to the area of its first point (with its share of the walls); `area` fills that whole area and `all` covers every area. An `erase` stroke starting in a free-hand area also counts as a reveal of that area (labyrinth window, notes), with the party's location at the stroke's last point in that area. The mask uncovers ordinary visible areas whole and, of visible free-hand areas, only what the strokes uncovered, clipped to the area with its share of the walls |
| `map_freehand_areas` | Free-hand areas: one point (`x`, `y`, map pixels) per area; the area is the one under the point with the current walls |
| `map_fog_snapshots` | The operations as they were when the map was last shown, for **Restore saved reveals** |
| `door_runtime_states` | Current lock state of doors that differ from their design |
| `passage_runtime_states` | Current state of individual portal entries and discovered secrets |

A `hide_all` operation for everyone (fog **Reset** without a party, or for
every party) clears the map's runtime door and passage states through triggers;
a party's own `hide_all` does not.

### Passages between maps

| Table | Content |
|---|---|
| `map_transitions` | Endpoints: map, names, type, position, designed and session visibility and availability, destination, arrival policy, notes, revision |
| `map_transition_travel` | Recent travel requests and results, so a repeated request is not executed twice |

Triggers keep endpoints and destinations inside one campaign.

### Room notes

| Table | Content |
|---|---|
| `room_notes` | Saved name and Markdown per room. A room is identified by `area_key`, a fingerprint of its rasterised interior, plus an anchor point; `revision` guards concurrent saves |
| `imported_room_notes` | The imported note library per map (name, Markdown, digest) |
| `room_note_archives` | Retained notes: text, origin and the geometry they belonged to |

### Double reveal

| Table | Content |
|---|---|
| `double_reveal_maps` | Alternate artwork file per map |
| `double_reveal_rooms` | Configured rooms: area key, anchor, destination map, whether the true appearance is shown, and `labyrinth_revert` (return to the initial look when covered in labyrinth mode) |
| `double_reveal_history` | Appearance changes for **Undo appearance change** |

### Maintenance

`image_retirements` (created on first use) lists artwork files waiting for
offline collection ([Operations](operations.md#retired-artwork)).

## Identity and versions

- **walls_version** changes when walls, alignment, enabled types, door settings
  or runtime door states change.
- **fog_version** changes with every fog operation and display change.
- **cache_token** is set when a map is created and when its artwork is
  replaced. Together with the map id it identifies one *incarnation* of a map.
- **room_notes_version** changes whenever a note on the map is saved or
  removed (maintained by triggers).
- **session_version** on campaigns advances with checkpoint restores.
- **background_version** on campaigns changes whenever the background is set,
  replaced or removed. The blank screen's display version is `blank` without a
  background and `blank:<background_version>` with one.

Clients send these values with requests that depend on them; the server refuses
stale requests with 409 Conflict.

## Room identity

Notes, double-reveal rooms and retained notes refer to rooms by `area_key`, a
hash of the room's exact pixel set at work resolution. As long as a room's
shape is unchanged, wall edits elsewhere keep the link. When the shape changes,
the link no longer resolves: notes are moved to `room_note_archives` and
double-reveal configurations are marked inactive. Changing `fog.work_max_dim`,
`fog.wall_thickness` or the image size changes every key.
