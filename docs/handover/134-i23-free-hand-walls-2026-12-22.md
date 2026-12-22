# I23: free-hand wall drawing, version 3.12.0 (2026-12-22)

## Request and decisions

Draw walls free-hand besides point-to-point walls. Mock-up first
(https://claude.ai/artifact/EJsTbM8Rp8gFkMeuGK6uHd); the user's decisions are in
[the TODO record](../todo/030-free-hand-wall-drawing-2026-12-22.md): a Detail
slider; join nearby wall ends and close the shape near the start; ordinary
walls afterwards; all wall types but doors and portals; wall editor only; no
wall eraser.

## Approach

Client-side only: the drawn walls are ordinary draft walls, saved by the
existing **Save wall set**. No server or schema change.

- **`static/js/freehand_walls.js`** (`LGFreehandWalls`): `simplify(points,
  tolerance)` is an iterative Ramer–Douglas–Peucker (every drawn point stays
  within the tolerance of the walls); `build(points, {detail, close,
  closeWithin, snap})` gives the walls and whether the line closed: a line of
  at least three walls ending within `closeWithin` of its start closes on its
  (snapped) start; otherwise both ends go through `snap`. Segments shorter than
  0.5 px are dropped. `KINDS`: wall, window, invisible, ethereal.
- **`admin_wall_editor.js`**: tool `freehand`. `onDragStart` hands the press to
  `freehandStart` before the endpoint-drag check, so in this tool a press on an
  endpoint draws from it (snapping) instead of moving it. Points are added every
  2 screen px (clamped to the image); the preview (`sketch`) is drawn in the SVG
  overlay: the raw line dashed, the resulting walls in gold with corner dots.
  Release: one `mutate({batch: true, before, after})`, so one Undo step. Escape
  cancels through `pz.cancelDrag()`, with the handler's `cancelMessage`. Snap
  uses the existing `snapped()` (10 screen px, the Snap checkbox);
  `closeWithin` is 12 screen px. `syncTool()` shows `#freehand-options` and
  disables door and portal types in the wall-type menu while the tool is
  selected (switching to Normal wall if one was selected).
- **`wall_editor.html` / `wall_editor.css`**: the tool option, the options box
  (Detail 1–20 px, default 6; Close the shape, default on), help text.

## Tests

- `python/tests/test_freehand_walls.js`: simplification (straight wobbly line,
  an L keeps its corner, every point within the detail of the walls, fewer
  walls with a higher detail), closing, snapping, too-short lines, the kinds.
- `python/tests/browser/test_freehand_walls.py`: preview while drawing, one
  Undo step and Redo, a shared corner, disabled door/portal types, drawing from
  an endpoint without moving it, closing, detail, Escape.
- `e2e/test_prep_tools.py::test_free_hand_wall_splits_a_room_for_the_players`:
  a wobbly free-hand line across the right room, saved; revealing the top half
  shows only that half to the player.

## Follow-up, version 3.12.1: status line in view

The user ran a test runbook
(https://claude.ai/artifact/1L5FgBmP4FisonrKhzE3iy): every step worked, but none
of the status messages appeared. `#wall-status` sat in the last side block of the
wall editor's sidebar, below Save and export, so it was off screen. It now sits in
`.wall-status-bar` over the map (top left; the zoom controls stay top right),
with `pointer-events: none` so it never takes a map click; `#wall-retry` beside it
keeps its clicks. The id is unchanged, so the tests that read it still apply.
