# Walls

Walls divide a map into **areas** (rooms). Clicking inside an area reveals or
hides the whole area, so the walls decide what one click shows. Walls only need
to nearly meet: they are drawn a few pixels thick when areas are calculated,
which closes small gaps. A map without walls is one big area.

## Wall types

| Type | Splits areas | Overlay in the fog editor |
|---|---|---|
| Wall | Yes | Magenta |
| Door | When **Doors split areas** is on | Blue |
| Locked door | When **Doors split areas** is on | Orange, dashed |
| Unlocked door | When **Doors split areas** is on | Orange |
| Secret door | When **Doors split areas** is on | Purple, dashed |
| Portal element | Yes | Silver, with coloured sides ([Doors and portals](doors-and-portals.md)) |
| Window / terrain | Yes | Green |
| Invisible | Yes | Yellow, dashed |
| Ethereal / passive | Never | Grey |

**Doors split areas** is a per-map setting (on by default for new maps,
configurable with `fog.doors_block`). With it off, rooms joined by doors form
one area.

## The wall legend: Show and Enabled

The editor's **Wall types** panel (in the menu bar, right) has two independent check boxes
per type:

- **Show** hides or shows that type in the DM's wall overlay. It is remembered
  in this browser per map and never changes the areas.
- **Enabled** decides whether the type takes part in area calculation. Press
  **Apply wall types** to save; the setting is stored per map on the server and
  affects both the DM's areas and the player image. Disabled walls stay stored
  and can be enabled again later.

**Show walls** turns the whole overlay on or off. The **Wall width** slider
(0.5 to 10 screen pixels, default 2) sets the overlay line width in both
editors; it is remembered per map in this browser and does not affect areas or
the player image.

Changing which walls count can merge rooms. Reveals are stored as clicked
points and replayed against the current walls, so a merged room can expose more
than before. Blank the player screen before changing walls during play, then
check the player preview.

## Supported wall files

| Source | Notes |
|---|---|
| Foundry VTT scene export JSON (v9 to v13+) | Scenes sidebar → right-click → **Export Data**. Includes size, padding, grid and background offset, so alignment is calculated |
| Foundry adventure or compendium JSON with `scenes[]` | Pick a scene in the editor |
| Foundry NeDB `scenes.db` (Foundry v10 and earlier) | One scene per line; pick a scene |
| Foundry NeDB `walls.db` or a JSON list of wall documents | No scene data: alignment starts at offset 0, scale 1 |
| Universal VTT `.dd2vtt`, `.uvtt`, `.df2vtt` | Dungeondraft, DungeonFog, Arkenforge and others |
| ZIP pack | Several scene exports (and other supported wall files) in one upload; at most 2,000 entries and 150 MiB unpacked |

Foundry v11 and later store worlds as LevelDB directories, which cannot be
uploaded. Export the scene with **Export Data**, or unpack the world with
`fvtt package unpack`. A `.db` extension alone does not make a file a wall
source: arbitrary SQLite databases are rejected.

Foundry wall types map as follows: normal walls to Wall, doors to Door, doors
with `ds: 2` to Locked door, secret doors to Secret door, limited sight and
terrain walls to Window, walls that block movement but not sight to Invisible,
and walls that block nothing to Ethereal. Both the v9 and v10+ value schemes are
understood.

NeDB files are replayed as record histories: later records replace earlier ones
with the same `_id`, and `$$deleted` records remove them. Files with invalid
numbers, impossible sizes or malformed records are rejected with an error; in a
ZIP pack a bad entry is skipped while usable entries import.

Files made by the [wall editor](wall-editor.md) carry a Looking Glass extension
that restores the exact wall types, passive segments and portal configuration.

## Saved wall sources

Each campaign has a library of wall sources. A source is an uploaded wall file,
stored unchanged in the database. A source can contain several scenes; each
non-empty scene is a **wall set**.

In the editor, open **Wall sources**:

1. Choose a file and press **Save source**. This stores it in the library and
   does not change the map.
2. Select the source and then the wall set. Wall sets are listed alphabetically
   (with natural number order) and show their wall and door counts and their
   position in the file.
3. Leave **Auto-align for this map** ticked to calculate the alignment for this
   image, or untick it to keep the map's current offset and scale.
4. Press **Apply selected wall set**. This replaces the map's walls at once. Fog
   history, the map image and **Doors split areas** are kept.

The same source can be applied to any map in the campaign without uploading it
again. Uploading identical bytes again reuses the existing source; changed bytes
create a new source. **Delete source** removes it from the library; walls already
applied to maps stay. **Refresh sources** reloads the list (for example after
saving a source in another tab). Selections in these dropdowns are remembered in
the browser per map. A source with no wall sets shows "No wall sets found" and
cannot be applied.

To use a source in another campaign, save the file there too.

## Alignment

Wall coordinates come from the scene, which can be padded or drawn at another
resolution than the image. Each map has an alignment that converts them:

```text
image coordinate = (source wall coordinate − offset) × scale
```

Auto-alignment computes the offset from the scene padding and background offset
and the scale from the image size against the scene size, so artwork exported at
twice the grid resolution still lines up.

To fine-tune it, open **Alignment** in the menu bar. Type Offset X/Y and Scale X/Y, or
use the arrow buttons (hold Shift for 10-pixel steps); the overlay updates as you
type. Press **Apply alignment** to save; the areas and the player image are then
recalculated. Because the offset is subtracted, increasing it moves the walls the
other way. If walls match in one corner but drift elsewhere, adjust the scale.

## Tips

- If one click reveals more than 60% of the map (configurable), the editor
  warns about a probable leak. Press Ctrl+Z, look for the gap in the wall
  overlay and close it in the wall editor.
- The demo map `docs/examples/demo-crypt.png` and its scene export
  `docs/examples/fvtt-Scene-demo-crypt.json` show automatic alignment with a
  padded scene and artwork at 1.5× scale.
