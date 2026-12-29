# SPEC-004: Walls, wall sources and alignment

Walls divide a map into areas. They come from uploaded wall files (Foundry VTT,
Universal VTT) or the wall editor, and are aligned to the artwork.

## Behaviour

- Walls need only nearly meet: they are drawn a few pixels thick when areas are
  calculated, closing small gaps. A map without walls is one area.
- **Wall types:** Wall (magenta), Door (blue), Locked door (orange, dashed),
  Unlocked door (orange), Secret door (purple, dashed), Portal element (silver),
  Window / terrain (green), Invisible (yellow, dashed), Ethereal / passive (grey,
  never splits). Doors split areas only when the map's **Doors split areas** is
  on (default on, `fog.doors_block`); the others always split.
- **Wall types panel:** per type **Show** (DM overlay only, per browser and map)
  and **Enabled** (takes part in areas; **Apply wall types** saves it per map on
  the server; disabled walls stay stored). **Show walls** toggles the overlay;
  **Wall width** (0.5–10 screen pixels, default 2) is per browser and map.
- Changing which walls count can merge rooms, and replayed reveals can then
  expose more.
- **Supported files:** Foundry VTT scene export JSON (v9–v13+, with alignment
  data); Foundry adventure or compendium JSON with `scenes[]`; Foundry NeDB
  `scenes.db` (v10 and earlier) and `walls.db` or a JSON list of wall documents
  (no scene data: offset 0, scale 1); Universal VTT `.dd2vtt`, `.uvtt`,
  `.df2vtt`; ZIP packs of these. Foundry v11+ LevelDB worlds are not accepted;
  arbitrary SQLite files are rejected.
- Foundry wall types map to Looking Glass types (both v9 and v10+ schemes);
  NeDB files are replayed as record histories. Invalid files are rejected; in a
  ZIP a bad entry is skipped. Wall-editor exports carry an extension that
  restores exact types, passive segments and portal configuration.
- **Wall sources:** each campaign has a library of uploaded wall files, stored
  unchanged; each non-empty scene is a **wall set**. **Save source** stores
  without changing the map; **Apply selected wall set** replaces the map's walls
  (fog history, image and Doors split areas kept), with or without
  **Auto-align**. Identical bytes reuse a source; **Delete source** keeps walls
  already applied. Selections are remembered per browser and map. A source is
  per campaign.
- **Alignment:** image coordinate = (source coordinate − offset) × scale.
  Auto-alignment uses the scene padding, background offset and image size
  against scene size. **Alignment** in the menu bar edits Offset X/Y and Scale
  X/Y (arrow buttons, Shift for 10-pixel steps, live overlay); **Apply
  alignment** saves and recalculates areas and the player image.

## Limits

- ZIP packs: at most 2,000 entries and 150 MiB unpacked.

## Sources

- [Walls](../../wiki/user/walls.md)
- [File formats: Wall sources](../../wiki/technical/file-formats.md#wall-sources)
- [docs/foundry-import.md](../foundry-import.md)
