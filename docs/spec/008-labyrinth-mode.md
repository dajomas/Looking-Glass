# SPEC-008: Labyrinth mode

In labyrinth mode only the last few areas uncovered stay uncovered for the
players; uncovering one more covers the oldest again. It is a setting per map.

## Behaviour

- In the Fog panel's **Labyrinth mode** box: **Only the last areas stay
  uncovered** turns it on; **Areas that stay uncovered** sets the window (1–99,
  default 3); **Apply** saves.
- **Players see areas seen before, dimmed** (off by default): areas uncovered
  earlier show grey to the players, as they look now. While the party is split,
  scribes decide this per party ([SPEC-009](009-split-party.md)).
- Revealing an area that is still uncovered makes it the newest again without
  counting extra. A door-arrow reveal or arriving through a passage counts like
  any reveal.
- **Hide area** covers an area and takes it out of the window. **Reveal all**
  uncovers everything; the next reveal shrinks back to the window. **Reset**
  covers everything and starts over. **Undo** brings back an area the last reveal
  covered.
- On the DM map, areas seen before but covered again are tinted purple (split
  party: each party's areas in its colour, striped where several parties went);
  never-seen areas show normal fog; Player preview hides the tint. The box shows
  how many areas are uncovered and how many were seen before.
- Changing the number applies at once; a smaller number covers the oldest areas.
- Turning labyrinth mode off keeps the map as it is. With dimmed areas shown to
  players it asks **Hide them** or **Reveal them** (including areas hidden by
  hand during the labyrinth).
- The players' automatic fit (and **F**) follows what they can see: uncovered
  areas, plus dimmed areas when shown.
- Double-reveal rooms can return to their initial look when covered
  ([SPEC-007](007-double-reveal.md)).
- A free-hand area takes one place in the window however much of it is erased,
  and keeps its erased parts when it leaves and comes back
  ([SPEC-010](010-free-hand-fog-areas.md)).

## Sources

- [Fog of war: Labyrinth mode](../../wiki/user/fog-of-war.md#labyrinth-mode)
- TODO I16 (labyrinth mode)
