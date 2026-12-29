# SPEC-003: Areas and fog of war

The map is divided into areas by its walls. The DM reveals or hides whole areas
with a click; players see only what is revealed, in an image the server renders.

## Behaviour

- **Areas:** walls divide the map into areas. A revealed area shows its walls,
  each only on the side of the room it belongs to, so a revealed room never
  exposes a sliver of the hidden room behind a shared wall or doorway.
- **Modes** (Fog panel): **Reveal area** (R) and **Hide area** (H) act on the area
  under a left click. A stationary right-click does the opposite of the mode for
  that click; right-drag pans.
- A single left click waits 400 ms so a double-click can be recognised; a
  double-click on a revealed area zooms the player screens to it. Right-clicks
  act at once.
- A click on an already revealed room in Reveal mode selects it (its notes show)
  without changing the fog.
- **Undo** (Ctrl+Z) undoes the last fog action; **Reveal all** reveals the whole
  map; **Reset** hides it (with confirmation, undoable). **Fog opacity (DM
  view)** sets how dark the fog looks to the DM; players always get opaque fog.
  **Player preview** shows the DM view with opaque fog.
- A click that reveals more than 60% of the map (configurable) warns of a
  probable gap in the walls.
- **Fog is a list of actions** (each reveal or hide is a point), replayed
  against the current walls: Undo is one step back, fog follows rooms when walls
  are aligned or edited, and merging rooms by changing walls can reveal more.
- Fog actions on a map not shown to players are saved for that map, with a
  warning in the editor.
- **Showing maps:** the Players panel has **Show to players**, **Blank**, **Open
  exact player image** (the exact image players receive), the live viewer count
  and the synchronization status. The map dropdown switches maps and makes the
  chosen one active. Each map remembers its fog; showing a map with saved
  reveals asks **Restore saved reveals**, **Reset fog and show map** (not
  undoable; restores door locks and secret doors; passage states unaffected) or
  **Cancel**. Opening an editor never changes what players see.
- **The player image** is built on the server from the artwork, the revealed
  areas, the fog colour, an inward soft edge (feathering never exposes hidden
  pixels) and the door arrows and passage markers players may see; scaled to at
  most 4,096 pixels on the longest side and sent as WebP (or JPEG or PNG).
  Players never receive the artwork, walls or notes.
- **Several DM tabs:** the editor polls every 15 seconds, so another tab's
  changes appear without reloading; unsaved drafts are never overwritten.

## Settings

- Reveal warning threshold (default 60%), fog colour, feathering, player image
  format and size: see [Configuration](../../wiki/technical/configuration.md).

## Sources

- [Fog of war](../../wiki/user/fog-of-war.md) (Areas, Revealing and hiding,
  Showing maps to players, The player image, Multiple DM tabs)
- [Architecture](../../wiki/technical/architecture.md) (how areas are found, the
  fog mask and the player image)
- Related: [SPEC-008 Labyrinth mode](008-labyrinth-mode.md), [SPEC-009 Split
  party](009-split-party.md), [SPEC-010 Free-hand fog areas](010-free-hand-fog-areas.md)
