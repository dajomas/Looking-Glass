# I7: campaign background for the blank player screen (2026-12-15)

Requested 2026-12-12 (TODO record `docs/todo/021-campaign-blank-screen-background-2026-12-12.md`),
implementation asked for on 2026-12-15. Version 2.2.0 (MINOR).

## Decisions

The three open questions of the TODO record were answered by Claude with these
defaults (the user can change them):

- **Text over the image:** hidden. With a background, the waiting screen shows
  only the image; the logo, campaign name and waiting text are not drawn over it.
- **Fit:** the whole image, fitted inside the screen (`object-fit: contain`) on
  black, so title cards and text in the artwork are never cropped.
- **Backups, copies, readiness:** included, like map artwork.

## Behaviour

- Campaign page → Settings → **Blank screen background** (`#campaign-background`,
  open when a background is set): preview, size, Upload / Replace, Remove.
- Stored like map artwork: validated, EXIF-rotated, re-encoded as RGB PNG under
  `maps/<campaign>/`. Upload limit and pixel limit as for maps.
- Players get it through `GET /api/c/{id}/background?v=`, scaled to
  `viewer.max_image_dim` and encoded in the player image format, cached as
  `cache/background_<campaign>_<version>.<ext>`. The DM preview
  (`GET /campaigns/{id}/background`) serves the same bytes.
- `GET /api/c/{id}/state` with no active map adds
  `"blank": {"version": "blank" | "blank:<n>", "background_url": … | null}`.
  The viewer swaps in only a decoded image, reports `loading` / `ready` /
  `failed` with that version, and the synchronization panel expects
  `blank:<n>` while a background is set.
- Upload, replace and remove publish `{"type": "refresh", "reason": "background"}`.
- Replaced, removed and deleted-campaign backgrounds are retired
  (`image_retirement.retire_campaign_backgrounds`); the offline collector
  treats `campaigns.background_file` as a reference.
- Backups: `campaign.background` flag and `background.png`; restore replaces or
  removes the target's background (the old file is retired). Schema 15–18
  backups never carry one. Campaign copies get their own copy (version 1);
  single-map copies do not touch it.
- Readiness: `background_unreadable` error linking to `#campaign-background`;
  the background counts towards the backup size estimate.

## Implementation

- Schema step 19: `campaigns.background_file`, `background_width`,
  `background_height`, `background_version` (default 0).
- `services/campaign_background.py` (new), `FogEngine.background_bytes`,
  `image_retirement`, `campaign_backup`, `backup_room_notes.normalize_backup`,
  `duplication`, `campaign_readiness`, `viewer_sync` (blank detection).
- `web/admin/campaigns.py` (upload, remove, preview; retire on delete and
  restore), `web/admin/pages.py` (viewer-status expected version),
  `web/viewer/api.py` (state, background route).
- `web_html/admin/campaign.html`, `web_html/viewer/display.html`,
  `static/js/viewer_display.js`, `static/css/viewer.css`, `static/css/common.css`.
- Wiki: campaigns and maps, player screen, campaign tools, HTTP API, data
  model, file formats, operations, architecture. Release notes 2.2.0.

## Tests

- `test_campaign_background.py` (11): versions and URLs, set/replace/clear with
  retirement, scaled and cached player copy, backup round trip, restore of a
  backup without background, five rejected malformed backups (no change),
  schema 18 restore, campaign and map copies, readiness.
- `test_campaign_background_web.py` (4): upload to blank player screen (state,
  image, stale version, preview, live refresh, sync blank), replace and remove,
  CSRF/permissions/invalid upload/viewer scope, backup ZIP entry, copy,
  retirement on campaign deletion.
- `test_viewer_background.js` (5): decode-then-show, no reload of an unchanged
  background, removal, failed decode, map shown while a background decodes,
  older state responses.
- `test_image_retirement.py`: background references block collection.
- Updated: `test_room_note_archive_portability_web.py` (schema 19).
- e2e journey `test_blank_screen_shows_the_campaign_background`
  (`e2e/test_campaign_features.py`), for the next `tools/run_e2e.sh` run.

## CI

- Run 49561176084 (12a9f44, 2.2.0): Python/HTTP failed 3 tests, the other four
  jobs passed. `_back()` appended `?ok=` after the `#campaign-background`
  fragment (the confirmation was never shown), and the retirement test saw a
  second, empty `retire_paths` call for campaigns without a background. Fixed in
  2.2.1: `_back()` puts the query before a fragment, and
  `retire_campaign_backgrounds` skips empty lists.
- Run 49562538048 (e1bd720, 2.2.1): all five jobs green.

## End-to-end

- `e2e-results/20261215T143532Z` (commit 6af197c, user run 2026-12-15): 60/60
  passed, 30 Chromium and 30 Firefox, including
  `test_blank_screen_shows_the_campaign_background` in both browsers.

## Status

Accepted and closed by the user on 2026-12-15 after a live test.
