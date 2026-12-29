# SPEC-007: Double reveal

Selected rooms get a second appearance: players first see the **initial**
artwork; the DM later reveals the **true** appearance, optionally leading to
another map.

## Behaviour

- **Preparing** (Double reveal menu): upload an **alternate image**, a full copy
  of the map with the true appearances, of exactly the same pixel size and
  aligned; **Preview initial** / **Preview true** (DM-only). Select a room with
  **Select double-reveal room (fog unchanged)**, enable it, optionally choose a
  destination map in the campaign, **Save room configuration**; **Done — return
  to fog** ends selection. Room-note selection and double-reveal selection
  exclude each other; a fog mode or R/H also ends it.
- **During play** a normal reveal shows the initial artwork. DM-only badges: an
  amber **2** (still initial), a cyan **↗** (true room with a destination), and
  **↺** for a room that reverts in labyrinth mode.
- **Ctrl+left-click** a **2** room shows its true appearance (only the room's
  interior changes; it can be prepared while hidden). Ctrl+left-click a **↗**
  room travels after confirmation: players switch to the destination map and
  its editor opens; the destination keeps its fog, doors and appearances.
  Travel needs the room revealed and its map shown. A second Ctrl-click within
  600 ms of a true reveal is ignored.
- Panel buttons: **Reveal true appearance**, **Restore initial appearance**,
  **Undo appearance change** (separate from fog Undo), **Open destination map**.
- Fog Undo, Reveal all, Hide, Reset and revisits do not change appearances;
  appearances and their undo history survive reloads and restarts. Players have
  no travel control.
- **Labyrinth mode:** a room keeps its true look when covered, unless **Reverts
  to the initial look when covered in labyrinth mode** is ticked; the revert is
  an appearance change (undoable with Undo appearance change). Ctrl+click does
  not count as uncovering. Dimmed, a reverted room shows its initial artwork.
- **Maintenance:** a new alternate image keeps every room's state and must have
  the same size; replacing the main image then also needs the same size;
  disabling a room removes its configuration and history; a room whose shape
  changes with walls or alignment is marked inactive; deleting a destination
  map clears links to it; backups include the alternate image and the state.

## Sources

- [Double reveal](../../wiki/user/double-reveal.md)
