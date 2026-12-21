# I18 step 1: split party in fog and labyrinth, version 3.4.0 (2026-12-20)

## Request

Split party (design in [todo 026](../todo/026-split-party-2026-12-20.md)):
up to three parties per campaign, each with its own fog on every map, an
active party, per-party labyrinth settings, and DM-only location markers.
Step 1 covers the fog and labyrinth. Party screens and a map per party
(step 2), scribes (step 3) and the route trail (shelved) are not built yet.

## Data model

- **Schema step 24** (`db.py`):
  - `fog_ops` is rebuilt with the ops `split` and `merge` and the columns
    `party` (null: everyone) and `source`. Checks: split and merge always
    name a party, and a merge names a source; other ops have no source.
  - The door and passage reset triggers fire only for `hide_all` with no
    party.
  - New table `campaign_parties`: party, slot 1–3, name, and
    `labyrinth_size`/`labyrinth_explored`, where null means the map's setting.
  - `campaigns.active_party` and `next_party` are added. Party numbers are
    never reused, so history stays unambiguous.
- **Splits and merges are fog steps** written into every map of the campaign
  (`services/parties.py`, `_record`). Order and meaning therefore travel with
  each map's history, and backups and checkpoints need no id remapping.
- **The first split** writes `split(1, source null)` and `split(2, source null)`:
  the group becomes two parties. Later splits copy the active party. After the
  last join one party remains; the campaign does not go back to "no parties".
  That is deliberate: the group state in the replay misses that party's
  tagged steps, so a later split must copy the party, not the group.

## Replay

- `FogEngine.replay` keeps a `_PartyState` per party plus the group's.
  - Untagged steps go to every state.
  - A split copies its source (or the group).
  - A merge absorbs its source: windows are united by recency and trimmed,
    and `seen` and `last` are united.
  - A party without a split on a map (for example, a map added later) starts
    from the group's state on its first step.
- `FogOps` carries `party_sizes`, `view` and `explored`, with `with_view` and
  `with_labyrinth`.
  - `view` None is the union of all parties: the DM's map, `fog.png` and
    `labyrinth.png`.
  - `fog_repo.list_for_map(conn, map_id, view=ACTIVE)` and
    `access.fog_inputs(..., view)` default to the active party. That covers
    the player screen, `viewer-preview`, door arrows, labyrinth counts and the
    "already revealed" checks.
  - `view_key()` is part of the mask cache key and the viewer image file name.
- `FogEngine.dimmed(spec, ops)`: the party's dimmed choice, else the map's.
- `labyrinth.freeze_points` returns `(op, x, y, party)` per party, so turning
  labyrinth mode off keeps each party's map. (The todo had proposed "keeps the
  union"; per party is closer to "map stays as it is".) `revert_rooms`
  compares the union before and after.
- `fog_repo.add(..., party=ACTIVE)` tags new steps with the active party.
  Callers pass `None` for "everyone" (`?scope=all` on reveal-all and reset)
  or an explicit party (move, freeze).
- `fog_repo.undo` removes the newest step of the active party, or a step for
  everyone, made after the map's last split or merge. Undo never crosses a
  split or join.
- Switching the active party, splitting, joining and changing party settings
  bump every map's `fog_version`, take checkpoints of the active map, and
  notify every map.

## API and UI

- `web/admin/parties.py`: split, merge, active, settings and move (see wiki
  HTTP API).
  - The map payload has `parties` (`parties.payload`): the active party, and
    per party its slot colour, settings and `location`. The location is the
    newest reveal in the union replay (`PartyReplay.location`).
  - `viewer-preview?party=` shows another party's view.
- `static/js/party_bar.js` (`LGPartyBar`) drives the Parties box in the Fog
  panel.
  - Chips select the active party; keys 1/2/3 pick by slot.
  - Split with an optional name; Join with a target select.
  - **Move party** arms the next click; Esc cancels.
  - The scope checkbox adds `?scope=all` to Reveal all and Reset.
  - Active party settings.
  - `#party-markers` shows DM-only circles, scaled like the double-reveal
    markers.
- Not done in step 1: "Reset puts the parties back together" (from the todo's
  "also to settle") is not built. Reset for every party covers the fog and
  resets doors, but the parties stay; Join ends them.

## Backups and checkpoints

- Backup `campaign.parties` is `null` or `{active, next, list}`. The fog_ops
  rows carry `party` and `source`.
- `parties.validate_backup` checks:
  - each fog step's shape;
  - the list: 1–3 parties, unique numbers and slots, a valid name and
    settings;
  - that the active party is listed;
  - that `next` is greater than every party and source referenced.
  It runs before anything is written.
- Schemas 15–23 are still accepted: no parties and untagged steps. A legacy
  backup with party keys or split and merge steps is refused.
- Session checkpoints store `parties` plus `party`/`source` per fog step.
  `validate_ops` accepts legacy 3-key steps, and restore puts the parties back
  (`null` for old checkpoints). The last-shown snapshots store the party
  fields too.
- Tests downgrade backups through the shared helper `tests/backup_downgrade.py`
  (`strip_newer`).

## Tests

- `test_split_party.py`:
  - replay per party, union and merge;
  - a per-party labyrinth size;
  - split, active and merge through the service, including the slot and number
    rules;
  - a party reset that keeps doors, and undo stopping at the split;
  - labyrinth off frozen per party;
  - backup round trip, legacy and invalid backups, and checkpoint restore.
- `test_split_party_web.py` (CI): the HTTP flow including scopes, move,
  settings, merge, CSRF, a player refusal, and the editor page.
- Updated tests:
  - the JS route tests get `partyBar: null`;
  - the editor script version in the page test;
  - the schema-2 fog insert in `test_map_display.py`;
  - the upgrade invariants for the new columns.

## Status

- 3.4.0 failed CI: the mocked browser and live tests timed out because the
  editor never loaded its map. The cause was a temporal dead zone.
  `updateWallWidth` (a zoom callback during start-up) referred to `partyBar`,
  a `const` declared later. 3.4.1 declares it with `let` beside
  `doubleReveal`. The new `tests/browser/test_party_bar.py` covers:
  - chips and keys;
  - markers;
  - the scope query;
  - Move party;
  - split.
- User test (2026-12-21): the quick tests passed, with two remarks, fixed in
  3.5.0:
  - The Save button sat too close to the dimmed select (CSS margin).
  - After a join, the location became the joining party's newest area. Now
    `_PartyState.absorb` keeps the remaining party's `last` (taking the other's
    only when it has none). In a labyrinth it moves that area to the newest
    window position before trimming, so it stays uncovered.
- Side request in 3.5.0: the version number shows on the players' campaigns
  page. `show_version=True` comes from `viewer/pages.py`; the player display
  still shows no version.
- 2026-12-21: the user confirmed all three 3.5.0 changes. Step 1 is accepted.
