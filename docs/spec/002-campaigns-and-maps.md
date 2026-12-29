# SPEC-002: Campaigns and maps

A campaign is a set of battle maps, its assigned players and its play state:
which map the players see and how much of each map is revealed. Each campaign
has one owner (its DM); all its players see the same map at the same time.

## Behaviour

- The admin portal opens on **Campaigns**: the campaigns you can manage
  (superadmins: all; admins: their own) and a **New campaign** form (name,
  optional description).
- The campaign page lists the battle maps in play order (open, **Show**, move,
  rename, copy, delete; the shown map is marked; **Blank viewer screen**), the
  import forms, **Viewers**, **Viewer synchronization**, **Map passage
  connections**, **Settings** and links to the campaign tools.
- Deleting a campaign requires typing its name and removes its maps, notes,
  checkpoints, saved wall sources and background image.
- **Blank screen background:** while no map is shown, players see a waiting
  screen with the campaign name and "The Dungeon Master is preparing the scene…",
  or a campaign's own PNG, JPEG or WebP image, fitted on black without text.
  Connected screens update at once; it is in backups and copies, and the
  readiness check reports a missing file.
- **Importing a map:** an image (PNG, JPEG or WebP), optionally a wall file
  (Foundry VTT JSON or `.db`; Universal VTT `.dd2vtt`, `.uvtt`, `.df2vtt`) and a
  name (else the file name). Every image is stored as a static RGB PNG (first
  frame, EXIF rotation applied). A wall file is also saved in the campaign's
  wall-source library and applied at once when it holds one wall set.
- **Batch import:** several images and wall files (ZIP packs too) in one go;
  sources are saved first, images imported one by one with progress; a failed
  file does not undo the others. Nothing is paired automatically: an assignment
  table (remembered in the browser) picks source, wall set and auto-align per
  map. Needs JavaScript; the single form does not.
- **Showing a map:** **Show** makes it the active map. With saved reveals the DM
  chooses **Restore saved reveals**, **Reset fog and show map** (discard reveal
  history, restore door locks and secret discovery) or **Cancel**; a map with no
  effective reveals is shown fogged without asking. The editor's map dropdown
  applies the same choice.
- **Replace image** keeps walls, fog history and notes and updates sizes, caches
  and the player image; with double-reveal artwork the new image must have the
  same pixel size. Passage endpoints keep their pixel positions.
- **Copies:** **Duplicate map** and **Duplicate campaign** make clean copies:
  artwork (separate files), alignment, walls, door and portal design, passage
  endpoints, appearance and boundary settings, free-hand areas, room names and
  notes, retained notes, the note library; a campaign copy also keeps map order,
  description, wall sources and background. Copies start fogged, with no reveal
  history, runtime state, checkpoints or active map; a campaign copy has no
  viewers and is owned by the copier. Passages between copied maps are
  reconnected; a single-map copy drops links to other maps.
- **Deleting a map** removes its walls, fog history, notes and passage
  endpoints; passages elsewhere that pointed to it are marked broken. The
  artwork file stays until an operator collects retired artwork.

## Limits

- Upload size 150 MB and 400 million pixels by default (configurable).
- Player images at most 4,096 pixels on the longest side by default.
- Copy names 1–120 characters.

## Sources

- [Campaigns and maps](../../wiki/user/campaigns-and-maps.md)
- [docs/campaign-batch-import.md](../campaign-batch-import.md), [docs/image-retirement.md](../image-retirement.md)
- Scrying Glass connection: [SPEC-016](016-scrying-glass.md)
