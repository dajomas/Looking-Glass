# Doors and portals

Doors, secret doors and portals are drawn as walls (see [Walls](walls.md) and
the [wall editor](wall-editor.md)). During play they show **arrows**: small
indicators on the DM's map, and optionally on the player image, that point
through a passage into the next area.

## Door arrows

An arrow appears on a door when the area on one side is revealed and the area
on the other side is still hidden. In the fog editor:

- **Single-click** an arrow to reveal the area behind the door. This works even
  in Hide mode and does not change the selected mode. Ctrl+Z undoes it like any
  reveal.
- Only the visible arrow pixels are clickable; the pointer changes over an arrow.
- Arrow clicks take priority over area clicks.

Players see arrows only as hints in their image; they cannot click them.

## Locked and unlocked doors

Doors can be designed as **Locked door** or **Unlocked door** in the wall
editor, and their state changes during play:

| Arrow | Single click | Double click |
|---|---|---|
| Locked | Nothing | Unlock (fog unchanged) |
| Unlocked | Reveal the area behind it | Lock (fog unchanged) |

A single click on a door arrow waits 400 ms so a double-click is not first
taken as a reveal. Locks only govern the arrows: the DM can always reveal an
area with a normal click. Players see locked and unlocked doors as ordinary
doors.

Locked arrows use the **Locked door arrow color** (orange by default), unlocked
and plain doors the **Door arrow color** (blue by default). Both colours are set
per map in the Fog panel.

## Secret doors

A secret door shows a purple arrow to the DM only. **Double-click** it to
discover it: it turns into the type chosen in the wall editor (Door, Locked
Door or Unlocked Door) without revealing anything. Undiscovered secret doors
never appear on the player image. After discovery the door keeps its arrows,
also once both sides are revealed.

## Runtime state, Undo and Reset

Lock changes and discoveries are runtime state, separate from the fog:

- Fog **Undo** does not undo a lock change or discovery.
- Fog **Reset**, and **Reset fog and show map** when showing a map, return all
  doors and portal entries to their designed state.
- Restoring saved reveals, reloading and restarting the server keep the state.
- Saving new walls in the wall editor resets the state of the replaced walls.

## Portals

A portal pair links two places on the same map: walking through one leads out
of the other, like a teleport or a hidden chute. A pair consists of two
**Portal element** walls, each with two sides; each side is an **Entry**, an
**Exit**, **Both** (Entry and Exit) or **None**. Configure them in the
[wall editor](wall-editor.md#portals).

In play:

- An Entry arrow appears when the area on its own side is revealed. A single
  click reveals the area behind the configured **remote Exit**, not the area
  next to the Entry.
- Each Entry has its own state: ordinary, locked, unlocked or secret, with the
  same single and double click rules as doors. Secret Entries are red on the DM
  map until discovered and become the configured type.
- The DM sees faint Exit hints where an incoming Entry is visible; Exit hints
  do nothing when clicked.
- Players see Entry arrows only (Both shows a double-headed arrow). They never
  see Exit hints or undiscovered secret Entries.

### Arrow colours on the DM map

| Item | Colour |
|---|---|
| Door | Blue `#46c0ff` |
| Locked or unlocked door | Orange `#ff9f43` (locked dashed) |
| Undiscovered secret door | Purple `#b07cff`, dashed |
| Portal Entry, Exit, Both | Silver `#c0c0c0` |
| Locked or unlocked portal Entry | Brown `#a66a3f` (locked dashed) |
| Undiscovered secret portal Entry | Red `#ff5252` |

### Route highlighting

With **Cycle visible Entry/Exit pairs** on, the fog editor highlights one
portal route at a time: the Entry arrow and its Exit flash alternately yellow
and blue. **Seconds per blinking pair** (1 to 15, default 5) sets how long each
route is highlighted. Only routes whose two arrows are both in view take part,
and at least two routes must qualify. A status line names the sections and
sides. The highlight never blocks clicks and never appears on the player
screen. Users who prefer reduced motion get a steady yellow highlight. Both
settings are remembered in this browser per map.

## Arrow visibility

The Fog panel has independent switches for the two screens:

| Switch | Effect |
|---|---|
| **Show door arrows (admin)** | DM arrows and their click targets. When off, arrows cannot be clicked (so locks cannot be changed) |
| **Show door arrows (viewer)** | Arrows on the player image |
| **Show portal arrows (viewer)** | Shown when the viewer switch is off: still show portal Entry arrows to players |
| **Show secret arrows (viewer)** | Shown when the viewer switch is off: still show arrows of discovered secret doors and Entries |

The two extra player options add up: an arrow matching either one is shown. A
secret that is still undiscovered is never shown to players. The switches are
saved per map and do not change walls, fog or door states. Changes to the
player settings refresh the player screens.
