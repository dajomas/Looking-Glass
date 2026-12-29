# SPEC-009: Split party

When the party splits up, each group gets its own fog, location, map and
player screen: at most three parties per campaign.

## Behaviour

- **Parties panel** (between Players and Fog): **Split the party** makes Party 1
  and a second party, or splits a third off the active party (optional name
  first). A new party knows everything its origin party knew, on every map.
- Party colours by slot: coral (1), lavender (2), lime (3). Party numbers are
  never reused within a campaign.
- One party is **active** (outlined; keys 1, 2, 3). Every fog action (reveals,
  hides, door arrows, passages, Undo) is for the active party, and the shared
  screen shows its fog. **Reveal all** and **Reset** are for the active party
  unless **Reveal all and Reset apply to every party** is ticked; a party's own
  Reset leaves doors and passages, a Reset for every party resets them.
- **Undo** undoes the active party's last action since the last split or join.
- The DM map shows what all parties together uncovered; a numbered circle in
  each party's colour (DM only) marks its location, the area it uncovered last.
  **Move party** sets it by hand.
- **Join** ends the active party: the chosen party then knows everything both
  saw, stays where it was, and becomes active. After the last join the campaign
  has one party again, keeping its name.
- **Active party settings:** name and, in labyrinth mode, its own window size
  (empty: the map's setting). **Open exact player image** shows the active
  party's view.
- **Party maps:** each party is on its own map; a new party starts on its
  origin's map; a party on another map says which. Choosing another active
  party takes the DM and the shared screen to its map. Show this map, Blank and
  passages move the active party only.
- **Party screens:** players ticked in a party (**Save players**) see that
  party's map and fog; a player is in at most one party; others (and the DM on
  the player screen) see the shared screen. **Shared screen shows only the
  background** hides the map on the shared screen while split.
- **Scribes:** a ticked player can be a scribe. While split, a party with a
  scribe sees, in labyrinth mode, its areas seen before dimmed, exactly what its
  scribes noted (overriding the map setting); a party without one sees none. A
  scribe's notes start with all their party had seen and grow with what it sees
  on every map; they move with the scribe; a party's Reset starts them over.
- When a party joins another, its players and scribes come along; if the
  remaining party is on another map, the DM goes there too. With one party
  left, everyone sees the shared screen again.
- Backups and checkpoints keep parties, their maps and fog and the
  shared-screen setting; party membership is not in backups, and a checkpoint
  leaves it as it is.

## Sources

- [Fog of war: Split party](../../wiki/user/fog-of-war.md#split-party)
- [docs/todo/026-split-party-2026-12-20.md](../todo/026-split-party-2026-12-20.md) (I18; the route trail is shelved as I21)
