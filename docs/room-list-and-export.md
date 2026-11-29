# List and export rooms

Two buttons sit at the top of the **Room notes** panel in the map editor.

- **List rooms** opens a dialog with every named room on this map, sorted by
  name: whether it has notes, and whether a matching Scrying Glass battle setup
  exists. The setup column uses the same name rules as the automatic room lookup
  (exact name or name plus a hyphen suffix, see [Scrying Glass](../scrying-glass.md)):
  "Yes · <setup>" for one match, "Yes · N setups" for several (hover for the
  names), or "No". When the lookup is disabled the column says "Lookup off";
  when Scrying Glass cannot be reached or the campaign is not accessible it says
  "Unknown" and the status line gives the reason. **Refresh list** checks again.
  The dialog only reads: no setup is loaded, and fog, rooms and the player
  screen are unchanged.
- **Export rooms** downloads `<map name>-rooms.md`: one level-1 heading per
  named room (sorted by name) followed by its notes, unchanged. The file can be
  imported again through **Import room notes**. Markdown characters in room
  names are escaped so names survive the round trip. If a note itself uses
  level-1 headings, those become separate rooms on import; use level 2 or lower
  inside notes.

Both use the map's saved room notes after the usual geometry reconciliation.
Unnamed areas are not listed or exported. Player accounts have no access.

## API (admin portal, campaign managers only)

- `POST /api/maps/{map_id}/room-list` (CSRF required, because it may sign in
  to Scrying Glass) returns `{ok, enabled, verified, message, rooms}`. Each room
  has `name` and `has_notes`; when `verified` is true it also has
  `setup_names` (exact match first) and `exact_match`. The database connection
  is closed before any outbound request; the per-worker catalog cache of the
  room lookup is shared, so one list makes at most one catalog fetch.
  Responses carry `Cache-Control: no-store`.
- `GET /api/maps/{map_id}/room-export.md` returns `text/markdown` as an
  attachment named after the map, with `Cache-Control: no-store`. It is read-only.

The viewer portal has neither route.
