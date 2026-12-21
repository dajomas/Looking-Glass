# I21: Route trail for the split party (2026-12-21)

## Idea

Shelved step 4 of the split party (I18): show each party's route through its
areas in the order it reached them. The user doesn't see it clearly yet but
wants to keep it for later.

## Thoughts so far (2026-12-21)

- **Data:** each party's fog history already holds the order of its reveals
  on every map, including Move party corrections, so a trail follows Undo,
  splits, joins and checkpoints by itself.
- **A first version could be:**
  - DM only: a dotted line per party in its colour, with arrowheads; the older
    part fades.
  - A "Show trails" tickbox in the Parties panel.
  - Points are where the DM clicked, not area centres (which can lie outside
    an L-shaped corridor).
  - Straight lines between points; routing along corridors around walls is
    much more work.
- **Tricky:**
  - Revealing is not always walking (a peek behind a door); Move party fixes
    that.
  - Backtracking overlaps lines; fading or the last N steps helps.
  - Each map shows only its own part of the trail.
- **Open questions:**
  1. Who sees it: the DM only, or also players (for example a party with a
     scribe)?
  2. Every reveal, or only reveals of new areas?
  3. The whole route, or the last N steps?
  4. Straight lines or routed along corridors?

## Status

Shelved (2026-12-21) at the user's request.
