# I4: Room notes List rooms and Export rooms (2026-11-29)

Requested 2026-11-29: two buttons at the top of the Room notes section —
List rooms (a modal grid of room names and whether a battle setup is available)
and Export rooms (all defined rooms with notes as Markdown).

## Decisions

- Scope is the current map: room notes are stored per map. "Defined rooms" are
  named rooms (`room_notes` rows); unnamed areas are not listed or exported.
- "Battle setup available" reuses the existing Scrying Glass lookup rules
  (setup_slug; exact or hyphen-suffixed variants; one matched campaign) and its
  per-worker catalog cache, so a list costs at most one catalog fetch. Disabled
  lookup shows "Lookup off"; access or connection problems show "Unknown" with
  the reason, never "No".
- The grid also shows whether each room has notes, which is useful with the export.
- Export format: one level-1 heading per room, sorted by name, followed by the
  note verbatim, so the room-note import reads it back (highest heading level =
  rooms). Markdown punctuation in names is backslash-escaped so names round-trip.
  Notes that themselves contain level-1 headings would split on re-import; this
  is documented rather than rewriting notes.

## Implementation

- `services/room_overview.py`: `named_rooms`, `with_setups`, `markdown`,
  `filename`.
- `web/admin/api.py`: `POST /api/maps/{id}/room-list` (CSRF, since it may sign
  in to Scrying Glass; DB closed before outbound HTTP; no-store) and
  `GET /api/maps/{id}/room-export.md` (attachment, no-store, read-only). Both
  call `room_notes.reconcile_map` first, like the library route, and require
  campaign management permission.
- `web_html/admin/map_editor.html`: List rooms button and Export rooms link at
  the top of `#room-panel-body`; `#room-list-dialog` with a sticky-header table;
  `static/js/room_overview.js` (names rendered with textContent; late responses
  after close are ignored); CSS in `admin.css`; cache tags bumped.
- Docs: `docs/room-list-and-export.md` (linked from README), release notes, TODO I4.

## Tests

- `python/tests/test_room_overview.py` (10): per-room setups from one fetch,
  "hallway" not matching "hall", disabled lookup without contact, unverified
  campaign and unreachable server, export round trip through the real importer
  including Markdown punctuation in names, sorting, filenames, buttons at the top.
- `python/tests/test_room_overview.js` (4): export link and endpoint, setup
  labels and status line, disabled/unknown wording, errors and late responses.
- `python/tests/test_room_overview_web.py` (3): auth, CSRF, other admins,
  viewer portal 404, no-store, disabled lookup, matched setups, download headers
  and re-importable content, fog unchanged.

Locally (Python 3.13 without FastAPI): service and JS tests pass, existing room
layout and Scrying Glass template tests pass; the web tests need CI.

## CI evidence

Run 46257161031 (`6fe456b`) succeeded with no failures or skips (published in
the following `ci: publish` commit): Python/HTTP 2,006 (was 1,993; includes the
10 service and 3 web tests), JavaScript 37 (adds `test_room_overview.js`),
browser 185, live 18, recovery 6. Manual acceptance is pending.

## Follow-up: imported-room dropdown width (2026-11-29)

The user reported (with screenshots) that the "Use imported room notes"
dropdown in the room editor grew wider than the panel when imported room names
were long. Cause: the panel's sizing rule covered inputs and textareas but not
`select`, which defaults to the width of its longest option. `.room-panel
select` now gets `width: 100%`, `max-width: 100%`, `min-width: 0` (closed
dropdown truncates; the open list still shows full names). Tests: a CSS check in
`test_room_overview.py` and a Chromium layout test
(`browser/test_room_import_select_width.py`) measuring the dropdown against the
panel with a 160-character name.
CI run 46258360518 (`a1c8e0b`) succeeded; the browser suite ran 186 tests,
including the new layout test.
The user confirmed the dropdown fix on 2026-11-29 ("Fix is good").

## Accepted closure (2026-11-29)

The user tested List rooms and Export rooms in the map editor, reported that
they work fine, and I4 was closed. Limits: checked in the user's environment
only; not part of the e2e suite; notes containing level-1 headings split on
re-import (documented).
