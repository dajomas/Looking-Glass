# I18 step 2: party maps and party screens, version 3.6.0 (2026-12-21)

## Request

Step 2 of the split party ([todo 026](../todo/026-split-party-2026-12-20.md)):
- party screens through logins (the DM assigns players to parties);
- a shared screen that can go background-only while split;
- a map per party, where the shared screen follows the active party's map;
- "Show this map" while split moves the active party.

## Data model: schema step 25

- `campaign_parties.map_id` (FK `maps`, ON DELETE SET NULL): the party's
  current map. Existing parties got the campaign's active map.
- `campaign_party_members(campaign_id, user_id, party)`:
  - PK (campaign, user), so a player is in one party at most.
  - Composite FKs to `campaign_parties` and `campaign_viewers`, both ON DELETE
    CASCADE, so leaving the campaign or the party ending removes the row.
- `campaigns.shared_blank`.
- Trigger `active_party_follows_shared_screen`: after an update of
  `campaigns.active_map_id` on a split campaign, the active party's `map_id`
  follows. The rest of the code (activate, travel, double-reveal step,
  checkpoints, map deletion) therefore keeps treating `active_map_id` as "the
  shared screen", and the active party moves with it. That is the "only the
  travelling party moves" rule, because the DM acts for the active party.

## Behaviour

- `services/parties.py`:
  - `split`: new parties get the shared screen's map.
  - `merge`: members move to the remaining party. If the active party joined,
    the active party and the shared screen go to the remaining party's map.
    With fewer than two parties, `shared_blank` is cleared.
  - `set_active`: also sets `active_map_id` to that party's map and bumps
    `session_version`. In the admin JS, `LGPartyBar.select` navigates to
    `/maps/<map>` when the party is elsewhere.
  - `set_shared_blank`: refused unless split.
  - `players` and `set_members`: only campaign viewers can be members; a
    player is moved from another party.
  - `screen(conn, user_id, campaign)` → `(map_id, party)`:
    - a member of a party in a campaign with two or more parties gets that
      party;
    - otherwise the shared screen: blank when `shared_blank` and split, else
      `active_map_id` with party None (the active party's fog).
  - `payload(..., map_id)`: a party's `map_id`/`map_name`, members, players and
    `shared_blank`. A party's location is shown only when it is on this map.
- Viewer API (`web/viewer/api.py`): `_screen`/`_view`/`_current` back `state`,
  `image` and `area-bounds`.
  - A party screen's version is `display_version + "@p<party>"`, so its sync
    status and the image check are its own.
  - `state` adds `"party"` (its name) for party screens.
  - The viewer JS is unchanged.
- The DM's viewer status (`admin/pages.py`) computes the expected version per
  player through `parties.screen`. `ViewerSync.snapshot` accepts a function
  of the user id.
- Notify: `map_changed` also notifies when the map is a party's map, and
  party actions send one `campaign_changed`. `checkpoint_if_active` also
  covers party maps, so "Show this map" with restore does not discard a
  party's recent fog.

## Backups and checkpoints

- `parties` gains `shared_blank` and each row gains `map`. Both are optional
  in `validate_backup`, so 3.4–3.5 backups (schema 24, now accepted) and
  checkpoints still load.
- `replace(conn, cid, value, remap)`:
  - upserts the parties, so members of kept parties survive;
  - remaps backup map ids (`mapping.get`);
  - puts a missing or foreign map on the shared screen's map.
- Members are not exported, like player access.

## Tests

- `test_split_party.py`:
  - maps per party, the trigger, `set_active`, members, `screen`, shared blank,
    payload, merge moving members, and cascades;
  - a backup round trip with remapped party maps;
  - checkpoint restore keeping members.
- `test_split_party_web.py` (CI):
  - a member's state and image;
  - "Show this map" moving only the active party;
  - an active switch moving the shared screen;
  - shared blank not affecting party screens;
  - viewer status.
- `tests/browser/test_party_bar.py`: map names on chips, players save, the
  shared checkbox, and navigating to the active party's map.
- The AST-extracted viewer route tests (`test_viewer_area.py`,
  `test_revealed_regions.py`) now also compile the screen helpers.

## Not in step 2

Step 3, scribes (dimmed view per player, knowledge travelling with a player),
is still to do.

## User test (2026-12-21)

- Fixed in 3.6.1: the user had party 2 (alice) on Maze 2 and party 1 on
  Maze 1. After joining party 2 into party 1, the shared screen and alice
  showed Maze 1 (correct), but the DM editor stayed on Maze 2. The merge
  handler in `party_bar.js` now uses the same `follow(state)` as `select`: when
  the active party is on another map, it navigates there. Covered by
  `test_join_takes_the_dm_to_the_remaining_partys_map`.
- Fixed in 3.6.2: the user split the party on Maze 1, put alice in party 2,
  and tried to show Maze 2 (from the editor and from the campaign page). Both
  failed with "Cannot check saved reveals. No map was displayed." The cause
  was in `GET /maps/{id}/display-options`:
  - For a map not on the shared screen it reads the last-shown snapshot through
    `restore_options.checkpoint_operations`, which built `FogOp(op, x, y)`
    without party/source.
  - The snapshot held the earlier test's split and merge steps. A `merge` with
    source None popped the group state, and `replay` then raised `KeyError:
    None` (a 500).
  - Fixes:
    - `checkpoint_operations(conn, map_id, like)` keeps party/source and takes
      the live history's replay settings, including the active party's view;
    - `replay` ignores a split without a party and never pops the group on a
      merge.
  - Regression test: `test_showing_a_map_reads_its_saved_fog_with_parties`.
- Fixed in 3.6.3: following the active party to another map reopened the
  editor with every sidebar section closed. `sidebar_sections.js` now has
  `LGSidebarSections.keepOpen()`, which stores the open section's id in
  `sessionStorage` (`lg-open-panel`). The next editor page opens that section
  once and clears the key. `party_bar.js` calls it before navigating. Covered
  in `test_sidebar_sections.js`.
- Changed in 3.6.4 (user request): the party bar moved out of the Fog panel
  into its own accordion panel, `#parties-panel` ("Parties"), between Players
  and Fog. `#party-bar` is now a div inside it; the ids and behaviour are
  unchanged. The browser tests open `#parties-panel`, and open the Fog panel
  for Reveal all.
- Changed in 3.6.5 (user request): `#party-scope-row` moved back into the Fog
  panel, below Undo, Reveal all and Reset. `party_bar.js` still shows it only
  while split.
- 2026-12-21: the user confirmed that everything works as expected. Step 2 (3.6.0–3.6.5) is accepted.
