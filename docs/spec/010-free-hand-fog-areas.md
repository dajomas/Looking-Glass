# SPEC-010: Free-hand fog areas

Chosen areas keep old-fashioned fog that the DM rubs away with the mouse
instead of revealing the whole area with a click.

## Behaviour

- The **Eraser** menu, right of Fog: **Mark areas** (a click makes an area
  free-hand, or ordinary again; **Done marking** ends it), **Erase fog** /
  **Paint fog back** (the left-drag brush; right-drag uses the other),
  **Circle** / **Square**, **Eraser size** (4–400 map pixels), **Uncover entire
  area** and **Cover current area** (the free-hand area the active party is in,
  one Undo step each; unavailable when it is not in one), **Cover free-hand
  areas again** (all of them, one Undo step).
- The panel opens by itself when a party enters a free-hand area and closes when
  every party on the map has left them (not while marking).
- While the panel is open, free-hand areas are hatched cyan for the DM and the
  eraser outline follows the mouse over them. A drag outside them still pans; a
  click inside is one dab.
- A stroke stays inside the area it starts in, never past its walls, not even
  into another free-hand area. The party marker goes to the stroke's last point
  in that area.
- Players see a stroke on release; with **Ctrl** held, as it is drawn. Each
  stroke is one fog action (one Undo step). Brush, shape and size are remembered
  per browser.
- A free-hand area counts as one area: a click (Reveal mode, panel closed) or an
  erase stroke makes it the party's current area without uncovering anything.
  **Hide area** covers it but remembers what was erased; entering again shows the
  erased parts. **Reveal all** uncovers it completely, **Reset** covers it.
- Uncovered wholly, its walls show exactly as with an ordinary reveal.
- Labyrinth mode: one place in the window; covered (or dimmed, only the erased
  parts) when it leaves, back with its erased parts on return.
- Split party: strokes are per party; the DM sees all; a join keeps what each
  party erased.
- Backups, checkpoints, the last-shown fog and map copies keep free-hand areas
  and strokes.

## Sources

- [Fog of war: Free-hand areas](../../wiki/user/fog-of-war.md#free-hand-areas)
- [docs/todo/029-free-hand-fog-areas-2026-12-22.md](../todo/029-free-hand-fog-areas-2026-12-22.md) (I22)
