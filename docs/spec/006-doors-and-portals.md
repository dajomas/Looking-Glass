# SPEC-006: Doors, secret doors and portals in play

Doors, secret doors and portals are walls with arrows: indicators that point
through a passage into the next area and reveal it with a click.

## Behaviour

- **Door arrows** appear on a door when one side is revealed and the other is
  hidden. A single click reveals the area behind it, also in Hide mode, without
  changing the mode; Ctrl+Z undoes it. Only the visible arrow pixels are
  clickable, and arrows take priority over area clicks. Players see arrows only
  as hints; they cannot click them.
- **Locked / unlocked doors:** a locked arrow does nothing on a single click and
  unlocks on a double click; an unlocked arrow reveals on a single click and
  locks on a double click (fog unchanged). A single click waits 400 ms for a
  possible double click. Locks govern only the arrows; the DM can always reveal
  with a normal click. Players see them as ordinary doors.
- Arrow colours per map in the Fog panel: **Door arrow color** (blue by default)
  and **Locked door arrow color** (orange).
- **Secret doors:** a purple arrow for the DM only; a double click discovers it
  and it becomes the type set in the wall editor (Door, Locked Door, Unlocked
  Door) without revealing anything. Undiscovered secret doors never appear on
  the player image; discovered ones keep their arrows.
- **Runtime state:** locks and discoveries are separate from the fog. Fog Undo
  does not undo them; Reset and **Reset fog and show map** return all doors and
  portal entries to their designed state; restoring reveals, reloads and
  restarts keep them; saving new walls resets the replaced walls' state.
- **Portals** link two places on one map. An Entry arrow appears when its own
  side is revealed; a single click reveals the area behind its remote **Exit**.
  Each Entry has its own state (ordinary, locked, unlocked, secret) with the door
  click rules; secret Entries are red for the DM until discovered. The DM sees
  faint Exit hints; players see Entry arrows only (Both: a double-headed arrow),
  never Exit hints or undiscovered secret Entries.
- **Route highlighting:** **Cycle visible Entry/Exit pairs** flashes one route at
  a time (Entry and Exit alternately yellow and blue), **Seconds per blinking
  pair** 1–15 (default 5), only routes with both arrows in view and at least two
  qualifying; never blocks clicks or reaches players; steady yellow with reduced
  motion; remembered per browser and map.
- **Arrow visibility** (per map, Fog panel): **Show door arrows (admin)** (off:
  arrows cannot be clicked), **Show door arrows (viewer)**, and when that is off
  **Show portal arrows (viewer)** and **Show secret arrows (viewer)** (discovered
  only). Changes refresh player screens; walls, fog and door states are unchanged.

## DM arrow colours

| Item | Colour |
|---|---|
| Door | Blue `#46c0ff` |
| Locked or unlocked door | Orange `#ff9f43` (locked dashed) |
| Undiscovered secret door | Purple `#b07cff`, dashed |
| Portal Entry, Exit, Both | Silver `#c0c0c0` |
| Locked or unlocked portal Entry | Brown `#a66a3f` (locked dashed) |
| Undiscovered secret portal Entry | Red `#ff5252` |

## Sources

- [Doors and portals](../../wiki/user/doors-and-portals.md)
- Portal configuration: [SPEC-005](005-wall-editor.md)
