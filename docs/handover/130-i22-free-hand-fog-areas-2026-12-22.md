# I22: free-hand fog areas with an eraser, version 3.9.0 (2026-12-22)

## Request and decisions

The DM marks areas between walls as **free-hand areas**, where the fog is rubbed
away with the mouse, with an **Eraser** menu item right of Fog for the shape and
size. Mock-up first (https://claude.ai/artifact/4No33khif4aLKi1NC5SPhV); the
decisions are in [the TODO record](../todo/029-free-hand-fog-areas-2026-12-22.md):
areas between walls; left-drag the selected brush and right-drag the other
(erase / paint fog back); Undo one stroke at a time; a drag shows to players on
release, Ctrl+drag immediately; per party while split; in labyrinth mode the
area counts as one, with what is covered and uncovered remembered; circle and
square.

## Data model (schema step 27)

- **`map_freehand_areas(id, map_id, x, y)`**: one point per free-hand area, like
  a reveal point, so areas follow wall edits. Toggling a point whose area
  already has a row deletes every row of that area.
- **`fog_ops`** was rebuilt with two new ops, `erase` and `paint`, and a
  `stroke` column (JSON, at most 200 000 characters). A check keeps
  `stroke IS NOT NULL` exactly for `erase`/`paint`. The other checks, the index
  and the Reset triggers are recreated as before.
- A stroke is `{"shape": "circle"|"square"|"all", "size": px, "points": [[x, y], ...]}`
  in map pixels; `services/freehand.parse` validates it and returns the
  canonical text (rounded to 0.1 px, at most 5000 points). `x`, `y` of the step
  is its first point. `FogOp.stroke` carries the text; `FogOps.freehand` the
  marked points.

## Replay and mask (`services/fog.py`)

- Each `_PartyState` keeps **layers**: lists of `(op, stroke)` in order. A
  stroke is appended to every layer of the parties it targets. A merge
  concatenates the layers of both parties (the union of what each erased);
  `hide_all` resets to one empty layer; `reveal_all` appends an `erase` stroke
  with shape `all`.
- An `erase` stroke whose first point is in a free-hand area also counts as a
  **reveal** of that area: labyrinth window, location, scribe notes.
  `revealed_labels` therefore includes entered free-hand areas (door arrows,
  room notes, labyrinth reverts all treat them as visible).
- `mask()`: ordinary visible areas whole (with their walls, as before), plus,
  for visible free-hand areas, the rasterized strokes clipped to
  `_labels_mask` of those areas. `freehand.draw` rasterizes each layer in order
  with PIL (circle: a line with round joints plus end discs; square: stamped
  squares along the path; `all`: fill) and ORs the layers.
- `dimmed_mask()`: a free-hand area seen before is dimmed only where its
  strokes uncovered it.
- `freehand_png()`: DM hatching of the areas at work resolution.

## Storage

Backups (schema 27; older backups get `stroke: null` and no areas; a legacy
backup carrying either is refused), `parties.valid_step` (a stroke step needs a
stroke that parses canonically, and only stroke steps have one), checkpoints
(fog rows carry `stroke`), the last-shown fog snapshots and map/campaign copies
(`map_freehand_areas` is an authored table) all carry the new data.

## API (`web/admin/api.py`)

- `GET /api/maps/{id}/freehand.png`, `POST /api/maps/{id}/freehand-areas/toggle`.
- `POST /api/maps/{id}/strokes`: adds a stroke step for the active party; the
  first point must be in a free-hand area (shape `all` is paint only and
  skips that). With `stroke_id` it rewrites the newest step's points (Ctrl live
  strokes; the step must still be the newest, with the same op and first
  point). Each request bumps `fog_version` and notifies players; `done: false`
  answers briefly and skips the checkpoint.
- The map payload has `freehand` (the points).

## Editor (`static/js/freehand_fog.js`)

- `#eraser-panel` sits right after the Fog panel in the accordion, so it is the
  menu item right of Fog. The eraser works while that panel is open.
- The module reads `freehand.png` into an ImageData: alpha > 0 means "in a
  free-hand area". `PanZoom.onDragStart` claims a press there (left: selected
  brush, right: the other), so outside the areas a drag still pans.
- While drawing, points are added every quarter of the eraser size and drawn
  on `#freehand-preview` (opaque dabs on a half-transparent canvas, clipped to
  the areas). On release one request saves the stroke; with Ctrl held a
  request goes every 200 ms (chained, never in parallel) and the last one has
  `done: true`. The preview is cleared when the new fog mask has loaded.
- A click in a free-hand area is a single dab; in **Mark areas** mode a click
  toggles the area. `#freehand-cursor` shows the eraser outline.
- Brush, shape and size are kept in `localStorage` (`lg:eraser`).
- A help topic "Eraser (free-hand areas)" was added.

## Tests

- `tests/test_freehand.py`: parsing, strokes clipped to the area and its walls,
  paint, square shape, Reset / Reveal all / hide-and-re-enter, labyrinth
  counting the area as one and remembering it, parties and joins, and storage
  through backups, checkpoints and copies.
- `tests/test_freehand_web.py` (runs in CI): marking, strokes outside an area
  refused, fog.png results, undo per stroke, cover again, bad strokes, live
  strokes and extending only the newest step.
- `tests/browser/test_freehand_eraser.py`: left/right drag, shape and size,
  dab, Ctrl live requests, marking, cover again.
- JS context tests that extract `onTap` got `freehand:null`.

## Notes

- A stroke that crosses a wall into another *visible* free-hand area also
  uncovers there; into an ordinary or hidden area it does nothing.
- Wiki: fog-of-war (Free-hand areas, menu bar), campaigns-and-maps (copies),
  data-model, http-api, file-formats.
