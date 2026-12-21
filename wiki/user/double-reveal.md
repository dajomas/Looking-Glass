# Double reveal

Double reveal gives selected rooms a second appearance. The players first see a
room as it seems (the **initial** artwork); later the DM reveals its **true**
appearance, for example an illusion dropping away or a collapsed floor exposing
stairs. Optionally the true room leads to another map.

**Double reveal** is an item in the fog editor's menu bar.

## Preparing

1. Upload an **alternate image**: a full copy of the map with the true
   appearances painted in. It must have exactly the same pixel size as the map
   image and be aligned with it; walls must stay the same.
2. Check both images with **Preview initial** and **Preview true** (DM-only
   tabs; nothing changes).
3. Tick **Select double-reveal room (fog unchanged)** and click a room. It is
   highlighted. Enable double reveal for it, optionally choose a destination map
   in the same campaign, and press **Save room configuration**. Repeat for other
   rooms.
4. Press **Done — return to fog** to leave selection mode and return to the Fog
   panel.

Room-note selection and double-reveal selection exclude each other. Choosing a
fog mode or pressing R or H also leaves double-reveal selection.

## During play

A normal reveal shows the room with its initial artwork. Configured rooms carry
DM-only badges in normal fog mode:

- an amber **2** for a room still showing its initial appearance,
- a cyan **↗** for a true room with a destination,
- a **↺** added for a room that reverts in labyrinth mode (see below).

**Ctrl+left-click** inside a room with a **2** shows its true appearance. Only the
room's interior changes; other rooms, walls and the fog stay as they are. The
appearance can be prepared while the room is still hidden.

**Ctrl+left-click** a **↗** room to travel: after a confirmation, the players
switch to the destination map and its editor opens for you. The destination's
fog, doors and appearances are kept. Travel needs the source room to be
revealed and its map to be shown to players. For 600 ms after a true reveal a
second Ctrl-click is ignored, so a quick double Ctrl-click cannot reveal and
travel at once.

The panel offers the same actions as buttons for the selected room: **Reveal
true appearance**, **Restore initial appearance**, **Undo appearance change**
(separate from fog Undo) and **Open destination map**.

Fog Undo, Reveal all, Hide, Reset and revisiting a room do not change
appearances. Appearances and their undo history survive reloads and restarts.
Players have no travel control; the DM decides when to move.

## Labyrinth mode

On a map in [labyrinth mode](fog-of-war.md#labyrinth-mode), a configured room
keeps its true appearance when it is covered, unless **Reverts to the initial
look when covered in labyrinth mode** is ticked in its configuration. Such a
room returns to its initial appearance as soon as it leaves the uncovered
areas, so the players find the illusion back (or the floor whole again) when
they return. The revert is an ordinary appearance change: **Undo appearance
change** brings the true look back. Fog Undo does not.

Ctrl+click does not count as uncovering an area and does not change a room's
place among the uncovered areas. With **Players see areas seen before,
dimmed**, a reverted room shows dimmed in its initial artwork.

## Maintenance

- A replacement alternate image keeps every room's appearance state (true rooms
  use the new artwork at once). It must have the same dimensions.
- Replacing the main map image while an alternate image exists requires the
  same dimensions as the current image.
- Disabling a room removes its configuration and history and restores its
  initial artwork.
- If walls or alignment change a room's shape, its configuration is marked
  inactive; remove it and configure the room again.
- Deleting a destination map clears the links to it.
- Campaign backups include the alternate image and the appearance state.
