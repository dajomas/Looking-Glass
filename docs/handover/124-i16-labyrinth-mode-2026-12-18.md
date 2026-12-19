# I16: labyrinth mode, version 3.1.0 (2026-12-18)

## What

The user's idea, with the decisions agreed on 2026-12-18 (see
`docs/todo/025-labyrinth-mode-2026-12-18.md`): per map, only the last N
uncovered areas stay uncovered for the players.

- **Admin:** areas seen before are tinted purple.
- **Players:** full fog there, or, optionally, a dimmed grey view.
- **Mode off:** the map stays as it is.
- **Double-reveal rooms:** can revert to their initial look when they leave
  the window.

## How

- Schema step 23:
  - `maps.labyrinth_enabled` (0/1), `labyrinth_size` (1–99, default 3) and
    `labyrinth_explored` (0/1).
  - `double_reveal_rooms.labyrinth_revert` (0/1).
  - Backups use schema 23. `normalize_backup` adds defaults for schema below
    23 and refuses legacy backups that already carry these keys. The test
    helpers that fake older schemas drop the keys.
- Replay:
  - `wall_model.FogOps` is a list with `labyrinth` (N or None).
    `repositories/fog_ops.list_for_map` fills it from the map, so every caller
    of `FogEngine.revealed_labels` follows labyrinth mode without changes:
    masks, the player image, door arrows, auto-fit, double reveal and
    transitions. Plain lists replay as before.
  - `FogEngine.labyrinth_state(area, ops, n)` returns `LabyrinthState`
    (visible, seen with points, window, all_mode, previously_seen):
    - A reveal moves the area to the newest place and trims to N.
    - Hide removes an area (also during reveal-all).
    - Reveal all shows everything until the next reveal.
    - Hide all clears both the window and what was seen.
- Rendering:
  - `previously_seen_interiors`; `labyrinth_png` tints them with
    `LABYRINTH_SEEN_RGBA` (168, 85, 247, 150) at work resolution.
  - `viewer_image` blends a grayscale copy of the current base (double-reveal
    composite included) at 45 % over the fog for previously seen interiors,
    when `MapSpec.labyrinth_explored` (in the cache identity) is set.
- `services/labyrinth.py`:
  - `update` stores the setting and bumps `fog_version`. Turning the mode off
    appends plain `hide` operations from `freeze_points`, never `hide_all`,
    whose triggers reset door and passage runtime states.
  - `revert_rooms(conn, engine, spec, segs, before_ops)` compares visible
    areas before and after. Marked, true rooms that left are reverted with
    `double_reveal.change`, which records history, so Undo appearance change
    restores them.
  - `summary` and `label_point` (verified with `label_at`).
- Hooks (revert after a fog insert): `api._fog_op` (now loads fog inputs for
  every action), the door-arrow reveal route, `door_actions`, and
  `map_transitions.travel` (target map; it builds spec and segments itself
  when the target is in labyrinth mode).
  - `_fog_op` no longer skips a reveal of a visible area in labyrinth mode,
    unless it is already the newest (refresh).
- API:
  - `GET /api/maps/{id}/labyrinth.png`.
  - `POST /api/maps/{id}/labyrinth` (CSRF) returns `reverted_rooms`.
  - The map payload has `labyrinth` (settings plus state: visible,
    previously_seen, all_revealed).
  - The double-reveal configure route takes `labyrinth_revert`.
- UI:
  - Fog panel fieldset `#labyrinth-controls` with Apply. Turning off asks for
    confirmation, and inputs are kept while edited (`dataset.dirty`).
  - `admin_map_editor.js` loads `labyrinth.png` with the mask and draws it
    over the fog except in Player preview.
  - The double-reveal option is `#double-labyrinth-revert`. Badges get ↺, and
    true rooms with revert but no destination are now badged too.
  - New `label.check.wrap-check` in `common.css`.
  - Asset versions are `labyrinth-1`.

## Tests

- `test_labyrinth.py`: window, refresh, hide/reveal all/hide all, the admin
  tint, the player view with and without dimming, the repository setting,
  turning off (plain hides, version bump, no resurrection when turned on
  again), size bounds, reverts (only marked rooms, undoable, none without the
  mode), label points, and the backup round trip with legacy defaults.
- `test_labyrinth_web.py` (CI): settings, CSRF and validation, the payload
  state, the overlay (DM only), the operations appended when turning off,
  refresh versus newest, and the editor controls.
- `test_labyrinth_markers.js`: ↺ badges and legend.
- Updated: legacy-backup helpers, the schema invariant, the archive schema
  23, and the door-arrow test namespace.

Checked visually: a five-room strip with N=2 (DM tint, full fog, dimmed).

## Live test and follow-up (3.2.0)

The user's live test of 3.1.0 (CI run 50284632179 green):

- **Steps 1–3:** pass (window and refresh; doors, hide, reveal all, reset;
  dimmed view).
- **Step 5 (reverting double-reveal rooms):** to be tested later.
- **Step 4:** turning the mode off hid the dimmed areas. That was by design:
  dimmed exists only in labyrinth mode, and turning off keeps only the window
  uncovered. The user asked for a choice.

3.2.0 adds the choice:

- `labyrinth.freeze_points(..., reveal_seen)` returns `(op, x, y)`. The target
  is the visible areas, plus `previously_seen` when `reveal_seen` is set. It
  hides `plain - target` and reveals `target - plain`, so areas hidden by
  hand during the labyrinth are revealed too, since players saw them dimmed.
- `update(..., reveal_seen)`; `LabyrinthIn.seen` takes `"hide"` (default) or
  `"reveal"`.
- UI: `#labyrinth-off-dialog` (Hide them / Reveal them / Cancel) appears when
  turning off with `explored` on and `previously_seen > 0`; otherwise the
  confirm is as before. `admin_map_editor.js?v=labyrinth-2`.
- Tests: `test_turning_off_can_reveal_the_areas_seen_before` and
  `test_turning_off_with_dimmed_areas_revealed` (web).

## Double-reveal test and fit fix (3.2.1)

The user ran the five-part double-reveal runbook; all five tests passed
(marked rooms revert, unmarked ones keep their look, Undo appearance change,
Ctrl+click outside the window, the dimmed reverted look, manual hide). Then:
with the dimmed option, the player screen zoomed to the visible rooms only,
so dimmed rooms outside that box were cut off (also with F).
`FogEngine.player_visible` (mask plus `previously_seen_interiors` when
`labyrinth_explored`) now feeds the viewer state's `revealed_bounds`.
`revealed_area_signatures` (auto-zoom on new reveals) is unchanged.
Tests: `test_player_fit_covers_the_dimmed_areas_when_shown` and the web
`test_player_fit_includes_dimmed_areas_only_when_shown`.

## Status

Built in 3.1.0, the off choice in 3.2.0, the fit fix in 3.2.1 (CI run
50481775367 green). Accepted by the user on 2026-12-20: every runbook step
and the fit with dimmed areas (including F) work. I16 closed. The shuffling
labyrinth stays shelved (TODO 025).
The shuffling labyrinth is shelved (TODO 025).
