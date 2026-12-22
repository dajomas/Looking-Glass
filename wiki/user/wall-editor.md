# Wall editor

The wall editor is a separate admin screen for drawing and correcting a map's
walls. Open it from the fog editor with **Walls → Open wall editor**. Opening it
does not show the map to players or change the fog.

The editor works on a **draft** of the map's current walls. Nothing changes on
the map until you press **Save wall set**. A map without walls starts with an
empty draft.

## Tools

Choose a tool in the **Tool** menu and a wall type for new walls. What the
editor did last, or what it expects next, shows in a status line at the top
left of the map.

| Tool | Click |
|---|---|
| Add wall | Click the start point, then the end point. With **Snap to nearby endpoints** on (the default), a click within 10 screen pixels of an existing endpoint uses that endpoint. Escape cancels a pending start. A click outside the artwork places the point on the nearest image edge |
| Draw free-hand | Drag to draw a wall line; it becomes straight walls (see [Drawing walls free-hand](#drawing-walls-free-hand)) |
| Remove wall | Click within 10 screen pixels of a wall to delete it |
| Change wall type | Click a wall to give it the selected type |
| Edit | Click a wall to open its endpoint and type dialog |

Where walls overlap, the nearest one wins; zoom in to pick the right one.

From any tool, a stationary right-click or Ctrl+left-click on a wall opens the
**Edit** dialog without changing the selected tool. The dialog shows Endpoint 1
X/Y, Endpoint 2 X/Y (in image pixels) and the wall type. **Apply to draft** (or
Enter in a coordinate field) makes one undoable change; **Cancel** or Escape
makes none. Values outside the image are clamped to its edge; the two endpoints
must differ.

### Drawing walls free-hand

With **Draw free-hand**, drag on the map to draw a wall line, for example
along a cave wall. While you drag, a dashed line shows what you drew and gold
lines with dots show the walls it will become. When you let go, those walls are
added to the draft as one Undo step.

- The line becomes **straight walls**, because areas, doors, portals and the
  UVTT export all work with straight walls. **Detail** (1 to 20 image pixels)
  sets how far the walls may stray from your line: a low value gives many
  short walls that follow it closely, a high value fewer, longer walls.
- With **Snap to nearby endpoints** on, the start and end of the line join a
  wall end within 10 screen pixels. A drag that starts on an endpoint draws
  from it; in this tool it does not move the endpoint.
- With **Close the shape when I end near the start** on (the default), a line
  of at least three walls that ends within 12 screen pixels of its start
  closes into a shape.
- The walls get the selected wall type: Normal wall, Window / terrain,
  Invisible wall or Ethereal. Doors and portals can't be drawn free-hand; the
  wall type menu disables them while this tool is selected.
- Afterwards they are ordinary walls: move, edit, retype or remove each one
  with the other tools. Escape while drawing cancels the line. A plain click
  draws nothing.

### Moving endpoints

In any tool except Draw free-hand, press the left mouse button within 10 screen pixels of an endpoint
(the cursor becomes a hand) and drag it. All walls that meet at that corner
move together, so rooms stay closed. Hold **Alt** when you press to move only one
wall: the one whose line is nearest the pointer. Snapping to other endpoints and
the image edge applies while dragging. Escape cancels the drag; each drag is one
undo step. A plain click on an endpoint still does what the tool does, and a
drag away from endpoints pans the map. A move that would give a wall zero
length is refused. On touch screens one finger pans; use the Edit dialog to
move endpoints there.

### Navigation and history

Drag to pan, use the wheel to zoom and press F to fit. **Undo** and **Redo**
(Ctrl/Cmd+Z and Ctrl/Cmd+Shift+Z) cover up to 1,000 draft steps. Saving clears
the history.

## Saving

**Save wall set** does, in one step:

- replaces the map's walls with the draft,
- converts the current alignment into the wall coordinates and resets the
  alignment to offset 0 and scale 1, so the walls stay where they are,
- stores the draft as a wall-only UVTT file in the campaign's
  [saved wall sources](walls.md#saved-wall-sources), so it can be applied to
  other maps. Saving identical walls again reuses that source.

Fog history, door settings and disabled wall types are kept, and connected
player screens refresh. Saving resets runtime door locks and secret discovery
for the replaced walls to their designed state. The map is not shown or
blanked.

There is no autosave. Leaving the page with unsaved changes asks first, and
**Reload saved walls** asks before discarding the draft. If the walls, alignment or artwork
were changed in another tab since you opened the editor, saving fails with a
conflict: download the draft (see below) to keep your work, reload, and redo
the changes.

As with any wall change, blank the player screen first during play and check
the player preview afterwards.

## Downloading UVTT

**Download UVTT (current draft)** exports the draft, including unsaved changes,
without saving or applying anything. Tick **Include map image in download** to
embed the artwork for a self-contained file; otherwise the file holds walls
only. **Pixels per grid** (default 70) sets the units in the file, not the size
or position of the walls. The file can be uploaded again as a saved wall source.

See [File formats](../technical/file-formats.md#uvtt-export) for how the wall
types are written.

## Portals

Same-map portals are drawn as **Portal element** walls and configured in the
editor. See [Doors and portals](doors-and-portals.md#portals) for how they
behave in play.

1. Draw the portal sections with Add wall and the type Portal element (or
   change existing walls to that type). New sections have two **Unconfigured**
   sides.
2. Open **Portal configuration…** and select a section. Its two sides are named
   by compass direction (the top of the map is North; diagonal walls use NE, SW
   and so on). Map labels combine section number and side, such as `2.E`.
3. Give each side a role: **Entry**, **Exit**, **Both** or **None**. When you
   configure one side, an untouched opposite side becomes None.
4. For an Entry or Both side, choose the destination section and its Exit
   side. Choosing an Unconfigured or None side as the destination turns it into
   an Exit. Set the initial state (ordinary, locked, unlocked or secret) and,
   for secret entries, what they become when discovered.
5. Press **Apply configuration to draft**. This is one undo step and keeps the
   dialog open, so you can configure the next section. **Close** or Escape asks
   before discarding edits that have not been applied.

Rules for a complete configuration:

- A pair is exactly two Portal elements on the same map; all routes of a
  section go to its partner.
- Each element has at most one None side.
- Every Entry routes to an Exit-capable side of the other element. Several
  Entries may share one Exit; every Exit needs at least one incoming Entry.

You may apply an unfinished section, but **Save wall set** and **Download**
refuse incomplete portals. **Reset pairing…** returns a section and its partner
to Unconfigured (geometry is kept) after you apply it.

**Portal overview** (in the toolbar and inside the configuration dialog) lists
every side with its role, initial state, discovered state, outgoing Exit and
incoming Entries. Both dialogs can be moved by dragging their title bar or by
focusing it and using the arrow keys (Shift for bigger steps); **Center** puts
them back in the middle.

## Secret doors

The Edit dialog of a secret door also sets what the **Secret door becomes**
when discovered: Door, Locked Door or Unlocked Door. See [Doors and portals](doors-and-portals.md).
