# I6: battle setups in Show named / unnamed areas (2026-12-07)

Requested 2026-12-07: "When `Show named/unnamed areas` is active, mark named
areas that have a battle setup in Scrying Glass blue." Version 2.1.0 (MINOR).

Item number I6 is used because I5 is the battle screen on
`features/claude-battle-viewer`, not on this branch.

## Behaviour

- Blue `(52, 152, 219, 110)`: named area whose name has at least one matching
  setup in Scrying Glass. Green: named, no setup. Red: unnamed. Hidden areas are
  included, as before. Blue is slightly more opaque than green/red so it stands
  out on dark artwork.
- Matching is exactly that of **List rooms**: `room_overview.with_setups`
  (cached catalog, campaign gate by exact display name, slug or slug-prefix
  setup names). Only geometry-matched named areas can turn blue.
- Legend: `Blue: battle setup (n) · Green: named (m) · Red: unnamed (k)`, where
  green counts named areas without a setup. With the lookup disabled the legend
  is unchanged (`Green: named · Red: unnamed`). With the lookup enabled but
  failing (unreachable, campaign not found, …): no blue, and
  `· Battle setups unavailable: <message>`.

## Implementation

- `room_notes.name_status_png(..., battle_names)` returns
  `(png, named, unnamed, battle)`; `named` still counts all named areas.
- `POST /api/maps/{id}/room-name-overlay` (CSRF) replaces the GET, because the
  check may sign in to Scrying Glass (same reason as `room-list`). The database
  connection is closed before the outbound request. The response adds `battle`
  and `scrying_glass: {enabled, verified, message}`.
- `static/js/room_name_overlay.js`: POST, `legendText()`; cache tag
  `room-names-battle-1`.
- Docs: wiki room notes and HTTP API pages, release notes 2.1.0, TODO I6.

## Tests

- `test_room_name_overlay.py`: blue/green/red pixels and counts; a detached
  record with a setup name stays red.
- `test_room_overview_web.py`: overlay disabled lookup (green), mocked catalog
  (blue, counts, `scrying_glass`), non-matching setup.
- `test_room_note_import_web.py`: POST, CSRF required, other DM refused.
- `test_room_name_overlay_battle.js`: legend variants and the POST call;
  existing overlay JS tests switched to POST.

## Status

Accepted and closed by the user on 2026-12-15.
