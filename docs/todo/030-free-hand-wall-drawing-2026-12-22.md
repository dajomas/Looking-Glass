# I23: Free-hand wall drawing (2026-12-22)

## Idea (user)

Besides point-to-point walls, draw walls free-hand with the mouse, in the
wall editor. The idea came up with I22, the free-hand fog areas.

## Mock-up (2026-12-22)

An interactive mock-up on a design canvas
(https://claude.ai/artifact/EJsTbM8Rp8gFkMeuGK6uHd), the wall editor with a new
tool **Draw free-hand**:
- Drag on the map: a dashed line shows what you draw, and gold lines with dots
  show the straight walls it will become.
- On release the walls are added to the draft as one Undo step.
- **Detail** (1–20 px): how far the walls may stray from the drawn line
  (Ramer–Douglas–Peucker simplification): fewer, longer walls or more, shorter
  ones.
- The start and end join nearby wall ends (with **Snap to nearby endpoints**);
  **Close the shape when I end near the start** closes a loop.

Why straight walls: area detection, doors, portals and UVTT export all work
with straight wall segments.

## Questions for the user

1. A drawn line becomes short straight walls; is the Detail slider the right
   control?
2. Join to nearby wall ends, and close the shape when ending near the start?
3. After drawing: ordinary walls, or kept together as one curve?
4. All wall types, or not doors and portals?
5. Only in the wall editor, or also in the fog editor during play?
6. Also remove walls by dragging over them (a wall eraser)?

## Decisions (user, 2026-12-22)

1. The Detail slider is fine.
2. Join to nearby wall ends, and close the shape when ending near the start: yes.
3. The drawn walls are ordinary walls.
4. All wall types except doors and portals (normal wall, window / terrain,
   invisible, ethereal).
5. Wall editor only (not in the fog editor during play).
6. No wall eraser: walls are removed with the existing Remove wall tool.

## Status

Closed; built in 3.12.0 with a status line fix in 3.12.1 (see
[handover 134](../handover/134-i23-free-hand-walls-2026-12-22.md)); accepted by
the user on 2026-12-22.
