# I16: Labyrinth mode (2026-12-18)

## Idea (user)

In labyrinth mode only the last X areas that were uncovered stay uncovered.
Once area X+1 is uncovered, the oldest area is covered for the viewers again.
On the admin screen, areas previously uncovered in labyrinth mode are shaded
in a different hue than areas not yet uncovered. X is configurable.

## Decisions (2026-12-18, after feedback)

- **Scope:** per map. Each map has its own setting: on or off, plus X.
- **Window:** the last X distinct areas.
  - Revealing an area that is already in the window moves it to the newest
    position; it does not count as a new area.
  - An area is what the walls enclose; walls never merge areas. Revealing the
    area behind a door (an arrow click) is an ordinary reveal and counts
    towards X.
- **Admin:** shows three states:
  - never revealed: normal fog
  - in the window: clear
  - previously seen: a new hue, distinct from the named-areas overlay
    colours, with a legend
- **Players:** re-covered areas get full fog by default. An option, off by
  default, shows them dimmed ("explored").
- **Turning the mode off:** the map stays as it is; only the areas in the
  window remain uncovered.
- **Hide, reveal all, hide all:**
  - A manual hide takes the area out of the window.
  - Hide all empties the window.
  - Reveal all reveals everything and leaves the mode on; the next reveal
    shrinks the map back to the last X areas.
- **Viewer auto-fit:** it follows the revealed region, so it shrinks as old
  areas are covered. This is wanted.
- **Backups:** the new map columns get a schema step, and older backups
  default to "off".
- **Double reveal:**
  1. Ctrl+click (show the true appearance) does not count towards X and does
     not refresh an area's place in the window.
  2. A per-room option in the double-reveal configuration, "Reverts when
     covered in labyrinth mode", is off by default (the true appearance
     stays). When it is on, a room that leaves the window returns to its
     initial appearance.
  3. The admin marks rooms that will revert.
  4. With the dimmed option, a previously seen room shows dimmed in the
     appearance it had when it was covered; a reverted room therefore shows
     its initial artwork.
  5. Travel (↗) is unaffected; each map has its own window.

## Shelved

- Shuffling labyrinth: covered rooms get a different appearance from a set
  of artworks. It is interesting but needs more preparation by the DM. Look
  at it after labyrinth mode, and at how to make it easy to prepare.
