# SPEC-005: Wall editor

A separate admin screen for drawing and correcting a map's walls on a draft,
saved in one step. Opening it never shows the map to players or changes the fog.

## Behaviour

- Opened from the fog editor with **Walls → Open wall editor**. It works on a
  **draft** of the map's walls; nothing changes until **Save wall set**.
- A status line at the top left of the map says what the editor did last or
  expects next.
- **Tools:** **Add wall** (start and end point; **Snap to nearby endpoints**, on by
  default, joins endpoints within 10 screen pixels; Escape cancels a pending
  start; points outside the artwork go to the nearest edge), **Draw free-hand**,
  **Remove wall** (within 10 screen pixels), **Change wall type**, **Edit**. Where
  walls overlap, the nearest wins.
- A stationary right-click or Ctrl+left-click on a wall opens the **Edit** dialog
  (endpoints in image pixels and type) from any tool; **Apply to draft** is one
  undoable change; values are clamped to the image; endpoints must differ.
- **Draw free-hand:** a drag becomes straight walls within **Detail** (1–20 image
  pixels) of the line, previewed while drawing and added as one Undo step. Ends
  snap to wall ends within 10 screen pixels; a drag starting on an endpoint draws
  from it. **Close the shape when I end near the start** (default on) closes a
  line of at least three walls ending within 12 screen pixels of its start. Wall,
  Window / terrain, Invisible or Ethereal only: door and portal types are
  disabled for this tool. Escape cancels; a plain click draws nothing. The
  result is ordinary walls.
- **Moving endpoints:** in any tool except Draw free-hand, dragging within 10
  screen pixels of an endpoint moves every wall meeting there (Alt: only the
  nearest wall), with snapping; Escape cancels; one undo step per drag; a
  zero-length result is refused. On touch screens one finger pans (use Edit).
- Drag pans, the wheel zooms, F fits. **Undo** / **Redo** (Ctrl/Cmd+Z,
  Ctrl/Cmd+Shift+Z) cover up to 1,000 draft steps; saving clears them.
- **Save wall set** replaces the map's walls, bakes the alignment into the wall
  coordinates (offset 0, scale 1) and stores the draft as a wall-only UVTT file
  in the wall sources (identical walls reuse a source). Fog history, door
  settings and disabled wall types are kept; runtime door locks and secret
  discovery for the replaced walls reset; player screens refresh.
- No autosave: leaving with unsaved changes asks; **Reload saved walls** asks
  before discarding. Saving after the walls, alignment or artwork changed in
  another tab fails with a conflict.
- **Download UVTT (current draft)** exports the draft, unsaved changes included,
  optionally with the map image; **Pixels per grid** (default 70) sets the file's
  units only.
- **Portals:** Portal element walls are configured in **Portal configuration…**:
  sides named by compass direction (labels such as `2.E`), roles **Entry**,
  **Exit**, **Both** or **None**, destination and initial state (ordinary,
  locked, unlocked, secret; secret entries also their discovered state). A pair
  is two Portal elements on one map; each element has at most one None side;
  every Entry routes to an Exit-capable side of the partner and every Exit needs
  an Entry. Save and Download refuse incomplete portals. **Reset pairing…**,
  **Portal overview**; both dialogs are movable (title bar or arrow keys) with
  **Center**.
- A secret door's Edit dialog sets what it becomes when discovered: Door, Locked
  Door or Unlocked Door.

## Sources

- [Wall editor](../../wiki/user/wall-editor.md)
- [File formats: UVTT export](../../wiki/technical/file-formats.md#uvtt-export)
- [docs/wall-editor.md](../wall-editor.md), [docs/portal-configuration-apply.md](../portal-configuration-apply.md)
- [docs/todo/030-free-hand-wall-drawing-2026-12-22.md](../todo/030-free-hand-wall-drawing-2026-12-22.md) (I23)
