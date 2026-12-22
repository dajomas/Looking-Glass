# Fog editor: menu panel in its own column, version 3.13.0 (2026-12-22)

## Request

A follow-up to I19 (handover 129): an open menu panel lay over the left of the
map, which turned out not to be useful. The map should fit between the left
panel and the Room notes panel, folded in or expanded.

## Change

- `sidebar_sections.js` toggles `main.editor.menu-panel-open` whenever a
  section is open (on toggle and after restoring the remembered section).
- `admin.css` (wide screens, `min-width: 1001px`): with `menu-panel-open` the
  grid has three columns, `330px minmax(0,1fr) 340px` (`48px` with Room notes
  folded in); the viewport is column 2, Room notes column 3. The panel itself is
  still the absolutely placed `.panel-content` at the left, 330 px wide, which is
  now exactly the empty first column; its shadow is dropped. Narrow screens keep
  the overlay (no room for three columns).
- `admin_map_editor.js`: a `ResizeObserver` on the viewport refits the map
  (`pz.fit()`, 80 ms debounce) when the viewport's size changes, ignoring the
  first report. This covers a panel opening or closing and Room notes folding.
  The DM's zoom resets on such a change, as on a window resize.

## Tests

- The E2E helpers wait for the map to stop moving after closing (or, in the
  eraser journey, opening) a panel before they work out where to click:
  `settle_map` in `e2e/support.py`, the same loop in `live_e2e/support.py`'s
  `gesture`. Without it a click would land where the map was before it refit.
- `test_labyrinth_web.py` follows the editor script's cache tag.
- Checked by screenshot in the real styles: Fog panel open, the map fitted
  between the panel and Room notes, and fitted to the wider space after closing.

## Follow-up, version 3.13.1: cut-off map state

The E2E run of 3.13.0 (63 passed, 1 error) caught an uncaught page error in
Firefox during `test_room_notes_imported_from_markdown`: `state is null` in
`room_edit_marker.mapChanged`, called from `applyState` via the first
`readState`. The import form reloads the page while that first request is in
flight; Firefox cuts the response off, `LGApi` returns `null` for a body it
cannot read (it throws only on HTTP errors), and `applyState(null)` failed. Not
caused by the panel change; it is a race that this run happened to hit.
`readState` now throws on a non-object response, so it takes the normal failed
load path (`loadError`, Reload map; the 15-second poll ignores it).
