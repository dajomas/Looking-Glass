# Scrying Glass change feed, version 2.5.0 (2026-12-16)

## Report

During the I9 live test (steps 1–3 passed; the button disappears after
creating, as intended) the user noted: adding or removing a battle setup in
Scrying Glass did not appear or disappear in Looking Glass by itself. Lookups
happened only when a room was selected, and answers were cached for up to 60 s
on the server and in the browser.

## Fix

Uses the Scrying Glass event feed (`GET /api/integration/v1/campaigns/{id}/events`,
see `docs/todo/024-scrying-glass-integration-api-2026-12-15.md`), as the API
summary recommends (about every 15 s). This is also the basis for I12 and I13.

- `services/scrying_glass_connection.py`:
  - `parse_events` returns (types, next cursor, more); cursors are str or int,
    at most 200 characters.
  - `campaign_events(token, sg_id, after)`: without `after` it returns only
    the current cursor.
  - `ChangeWatcher`/`watcher`: one entry per (campaign, Scrying Glass
    campaign, token hash), at most 64.
    - It polls at most once per `POLL_SECONDS` (15); between polls it returns
      the version or repeats the last failure.
    - It reads up to `MAX_EVENT_PAGES` (5) pages while `more` is true; more
      than that counts as a change.
    - `SETUP_EVENTS` (setup-created, setup-renamed, setup-deleted) bump
      `version` and forget the setup cache.
    - A `cursor_expired` (410) counts as a change and the cursor is fetched
      again.
    - `delete()` (disconnect) also forgets the watcher.
- `POST /api/maps/{map}/scrying-glass/changes` (CSRF, campaign manager)
  returns `{enabled, version, retry_after_seconds}`, or `enabled: false` when
  there is no campaign-token connection. Scrying Glass errors come back as
  `version: null` with `error`.
- `static/js/scrying_glass_room.js`:
  - `LGScryingGlassChanges` polls `/changes`. The first version is the
    baseline; a different one dispatches `lg-scrying-setups-changed`.
    `enabled: false` stops it; failures retry after 60 s; a hidden tab waits
    and a visible tab polls at once.
  - `LGScryingGlassRoom.refreshAfterChange` clears its cache, discards an
    in-flight answer (generation) and checks the selected room again.
    `create()` now relies on the same event for its re-check.
  - `room_notes.js` starts the poller only when the room panel has
    `data-scrying-changes="1"`, which `pages.map_editor` sets (`sg_follow`)
    for a campaign with a campaign-token connection. The first CI run failed
    because the mocked browser tests assert that opening the editor sends no
    POST, and the poller started unconditionally. It also refreshes the
    overlay;
    `room_overview.js` reloads an open List rooms dialog.
  - Asset versions are `scrying-changes-1`.

## Tests

- `test_scrying_glass_connection.py`: event parsing and URLs; the watcher's
  baseline, throttle, unrelated events, a setup change across pages, the page
  limit, an expired cursor, a kept failure and forget.
- `test_scrying_glass_connection_web.py`: `/changes` CSRF, versions, the error
  shape, disconnect forgets, not connected.
- `test_scrying_glass_room.js`: the re-check on a change (match appears and
  disappears, the create button follows), an in-flight answer discarded, the
  poller's versions, stop and back-off.

## Status

Built in 2.5.0 (CI run 49884511901 green). Accepted by the user on 2026-12-16:
setups deleted, created and renamed in Scrying Glass update the room panel,
the named-areas overlay and List rooms by themselves.
