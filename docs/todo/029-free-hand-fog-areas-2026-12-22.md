# I22: Free-hand fog areas with an eraser (2026-12-22)

## Request (user)

Designate areas as old-fashioned fog-of-war areas where the mouse clears the
fog. A menu entry directly to the right of "Fog" lets the DM choose the
eraser's shape and size. Make a mock-up first.

## Mock-up (2026-12-22)

An interactive mock-up on a design canvas
(https://claude.ai/artifact/4No33khif4aLKi1NC5SPhV):
- An **Eraser** menu item right of Fog. Its panel has:
  - **Mark areas**: click wall-bounded areas to make them free-hand (or
    normal again);
  - the brush: **Erase fog** or **Paint fog back**;
  - the eraser shape: **circle** or **square**;
  - the size: 10–160 px;
  - **Cover free-hand areas again**.
- On the map, dragging erases only inside free-hand areas, clipped to them,
  with an outline of the eraser under the mouse. Normal areas still uncover
  with one click.
- Questions for the user:
  1. Mark existing wall areas, or draw free shapes?
  2. A brush that paints fog back?
  3. Undo one stroke at a time?
  4. Do players see the fog go live while the DM drags, or on release?
  5. Split party: are erased parts per party?
  6. Labyrinth mode: are free-hand areas left out of the last-N window?
  7. Are circle and square enough?

## Decisions (user, 2026-12-22)

1. **Free-hand areas** are marked from the existing areas between walls.
2. **Brushes:** both erase and paint fog back. A left-drag uses the selected
   brush, a right-drag the other one.
3. **Undo** takes back one stroke at a time.
4. **Players' screens:** a drag shows when the mouse is released;
   Ctrl+drag shows it as you go.
5. **Split party:** the erased parts are per party.
6. **Labyrinth mode:** a free-hand area counts as one area in the last-N
   window, whatever part of it is uncovered. What is covered and uncovered in
   it is remembered when it leaves and re-enters the window.
7. **Eraser shapes:** circle and square.

Mock-up fix: a drag sometimes showed the browser's "not allowed" pointer and
erased nothing; it was a native drag or text selection starting. The map now
prevents the default on pointer down and drag start, and has no text
selection. Right-drag and Ctrl were added to the mock-up.

## Status

Closed; built in 3.9.0 (see
[handover 130](../handover/130-i22-free-hand-fog-areas-2026-12-22.md)); feedback of
2026-12-22 handled in 3.10.0 (see
[handover 131](../handover/131-i22-feedback-2026-12-22.md)) 3.11.0 (see
[handover 132](../handover/132-i22-live-strokes-and-cover-area-2026-12-22.md)) and 3.11.1 (see
[handover 133](../handover/133-i22-player-image-and-wall-lines-2026-12-22.md)); accepted by the user on
2026-12-22.
