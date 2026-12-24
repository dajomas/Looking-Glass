# Release notes

This file records user-visible changes per version. Versions follow semantic
versioning; see [versioning](handover/108-versioning-directive-2026-11-29.md).
Detailed decisions and evidence limits live in
[the handover records](../HANDOVER.md); changes before 2.0.0 are recorded there
and are not summarized here.

## Unreleased

No changes yet.

## 3.13.5 — 2026-12-24

### Changed

- `tools/merge.sh` is now one script for Looking Glass and Scrying Glass: it
  recognises the project by its version file and names it in the tag messages.

## 3.13.4 — 2026-12-24

### Changed

- `tools/merge.sh` puts the version tag on the merge commit on `main` (after the
  merges) instead of on `features/claude`. Version tags now mark releases on
  `main`, one per version; `latest` still moves to `main`.

## 3.13.3 — 2026-12-24

### Changed

- `tools/merge.sh` follows the Scrying Glass release script: a release with only
  documentation or test changes since the version's tag goes ahead without a
  new tag (code changes still need a version bump); branches missing from the
  clone are created from the remote; tags are fetched with `--force`.

## 3.13.2 — 2026-12-24

### Added

- `tools/merge.sh` releases `features/claude`: it cleans up the stored test
  results, tags the version, merges into `features/development` and `main`, and
  moves the `latest` tag (see the Releasing section of the testing page).

## 3.13.1 — 2026-12-22

### Fixed

- The fog editor could raise a script error when the page was left (or
  reloaded) while the map was still loading: a cut-off response was taken as an
  empty map. It now counts as a failed load.

## 3.13.0 — 2026-12-22

### Changed

- The fog editor's menu panels no longer lie over the map: an open panel takes
  its own column on the left, and the map fits between it and Room notes. The
  map also fits again when Room notes is folded in or out. On windows of 1000
  pixels or less the panel still lies over the map.

## 3.12.1 — 2026-12-22

### Fixed

- The wall editor's status messages (such as "Added 5 walls as one Undo
  step") were at the foot of the sidebar, out of sight. They now show at the
  top left of the map.

## 3.12.0 — 2026-12-22

### Added

- I23: **Draw free-hand** in the wall editor. Drag to draw a wall line; it
  becomes straight walls that follow it within the **Detail** setting (1–20
  px), added as one Undo step. The ends join nearby wall ends, and a line
  ending near its start closes the shape. All wall types except doors and
  portals; afterwards they are ordinary walls.

## 3.11.2 — 2026-12-22

### Fixed

- The Eraser menu's brush and shape rows (and other menu panels on a small
  window) were squeezed to fit the window, cutting their labels off. A panel
  taller than the window now scrolls instead.

## 3.11.1 — 2026-12-22

### Fixed

- I22: Ctrl+drag still did not show on the player screens: the server refused
  every player image (400), because the fog had changed again between the
  screen reading the state and asking for the image. When only the fog has
  moved on, the server now sends the image of the current fog; another map,
  artwork, walls or screen is still refused.
- I22: after **Uncover entire area** (or erasing up to a wall), a thin line of
  fog stayed along the walls between the free-hand area and an uncovered
  neighbour. Walls now show exactly as with an ordinary reveal. Cached player
  images are made again.

## 3.11.0 — 2026-12-22

### Added

- I22: **Cover current area** in the Eraser menu covers the whole free-hand
  area the active party is in again.

### Fixed

- I22: Ctrl+drag still did not show on the player screens while drawing. A
  screen dropped each refresh for the next one while still asking the server
  for the new state, which takes longer than the time between strokes. A
  refresh is now dropped only when a newer one is already on screen, and while
  one is loading, further notices wait for it (at most a second) instead of
  each starting another.

## 3.10.1 — 2026-12-22

### Fixed

- I24: party colours are now coral (party 1), lavender (party 2) and lime
  (party 3). Party 1's amber looked like the amber double-reveal badge, and
  party 2's cyan like the cyan travel badge. The new colours show on the
  party markers, the party bar and the labyrinth tint of a split party.

## 3.10.0 — 2026-12-22

### Added

- I22: **Uncover entire area** in the Eraser menu uncovers the whole free-hand
  area the active party is in.
- I22: the **Eraser** menu opens by itself when a party enters a free-hand
  area and closes when every party on the map has left them.

### Fixed

- I22: a stroke erased past walls into another uncovered free-hand area. A
  stroke now stays in the area it starts in.
- I22: after a stroke the party marker stood where the drag began; it now
  stands where the stroke ended.
- I22: with Ctrl+drag the player screens did not change until the drag
  stopped, because each update cancelled the image still loading. A screen now
  shows each image that arrives, unless a newer one is already shown.

## 3.9.0 — 2026-12-22

### Added

- I22: **free-hand fog areas**, cleared with an eraser.
  - A new **Eraser** menu item, right of Fog. **Mark areas** turns areas
    between walls into free-hand areas (and back); they are hatched on the DM
    map while the Eraser panel is open.
  - Left-drag in a free-hand area rubs the fog away (or paints it back, with
    **Paint fog back** selected); right-drag uses the other brush; a click
    makes one dab. The eraser is a circle or a square, 4 to 400 map pixels,
    and never reaches past the area's walls.
  - Players see a stroke when the mouse is released, or as you draw with
    Ctrl held. Undo takes back one stroke. **Cover free-hand areas again**
    paints over all of them.
  - A free-hand area counts as one area in labyrinth mode, and what was
    erased in it is remembered when it is hidden or leaves the window. While
    the party is split, each party has its own erased parts.
  - Backups, checkpoints, the last-shown fog and map copies keep free-hand
    areas and strokes. Backups from before this version still restore.

## 3.8.0 — 2026-12-21

### Changed

- I19: **the fog editor has a menu bar instead of a left-hand sidebar.**
  - The bar starts with the campaign and map switcher, then Players, Parties,
    Fog, Double reveal, Map passages, Walls, Alignment, Wall sources and
    Replace image. Reload map, Wall types and the **?** help are on the right.
  - Clicking an item opens its options in a panel that lies over the left of
    the map, so the map keeps its size. Clicking the item again, or the panel's
    **×**, closes it; with no panel open the map is fully visible.
  - The open panel stays open when you switch maps or reload, per browser tab.
  - **Alignment** is now its own item (it was inside Walls). **Wall types** no
    longer starts open.

## 3.7.3 — 2026-12-21

### Fixed

- The fix in 3.7.2 did not reach player screens whose image was already
  cached on the server: those kept showing dimmed areas with their walls cut
  out until the fog changed. Player images rendered by an older version are
  no longer reused.

## 3.7.2 — 2026-12-21

### Fixed

- Dimmed areas (areas seen before, in labyrinth mode) showed fog lines where
  their walls are. The walls between two dimmed areas, or between a dimmed and
  an uncovered area, now show dimmed too; walls next to never-seen areas still
  show only their seen side.

## 3.7.1 — 2026-12-21

### Changed

- While the party is split, a party with a scribe sees its noted areas dimmed
  whatever the map's **Players see areas seen before, dimmed** says; that
  option now only applies when the party is together.
- On your map, while the party is split, each party's areas seen before are
  tinted in that party's colour (stripes where several parties went), instead
  of all purple.

## 3.7.0 — 2026-12-21

### Added

- I18 (step 3): **scribes.**
  - In **Active party settings**, each ticked player has a **Scribe** tickbox.
  - While the party is split, a party's dimmed areas in labyrinth mode are what
    its scribes noted. A party without a scribe sees none.
  - A scribe's notes start with everything their party had seen and grow on
    every map.
  - The notes go with the scribe to another party; a party's own Reset starts
    them over.
  - Checkpoints keep the scribe history; backups leave it out, like players.

### Changed

- The per-party **Dimmed areas seen before** choice is gone: scribes decide
  it. The map's **Players see areas seen before, dimmed** still turns dimmed
  areas on or off.

## 3.6.5 — 2026-12-21

### Changed

- **Reveal all and Reset apply to every party** is back in the Fog panel,
  below the Reveal all and Reset buttons.

## 3.6.4 — 2026-12-21

### Changed

- **Parties** is its own sidebar panel, between **Players** and **Fog**,
  instead of a box inside the Fog panel.

## 3.6.3 — 2026-12-21

### Fixed

- Choosing a party on another map (or joining into one) opened that map with
  the Fog panel closed. The panel that was open stays open.

## 3.6.2 — 2026-12-21

### Fixed

- After a party had split and joined, **Show** (in the fog editor and on the
  campaign page) failed with "Cannot check saved reveals" for a map that was
  not being shown. The saved fog of that map lost which party each step
  belonged to, and replaying a join without its parties failed. The saved fog
  now keeps its parties, and the "restore or reset" question looks at what
  the active party would see.

## 3.6.1 — 2026-12-21

### Fixed

- After a **Join**, the DM's editor stayed on the joining party's map while
  the remaining party (and the shared screen) was on another map. The editor
  now goes to the remaining party's map, as it does when you choose an active
  party.

## 3.6.0 — 2026-12-21

### Added

- I18 (step 2): **party maps and party screens.**
  - Each party is on its own map. The shared screen shows the active party's
    map and fog, and choosing another active party takes you to its map.
    **Show this map**, **Blank screen** and passages move the active party
    only.
  - Under **Active party settings**, choose the players who see this party's
    screen. When they log in, they see their party's map and fog; everyone
    else sees the shared screen.
  - While the party is split, the shared screen can show only the campaign
    background.
  - A party's button names its map when that is not the one you are on; the
    location circles show only the parties on this map.
  - Backups (schema 25) and checkpoints keep each party's map and the
    shared-screen setting. Players' parties are not part of a backup.
  - The DM's viewer status compares each player with their own screen.

## 3.5.0 — 2026-12-21

### Added

- The players' campaigns page shows the version number in the header, as the
  DM pages do.

### Fixed

- After a **Join**, the remaining party keeps its own location instead of
  taking the joining party's newest area; in labyrinth mode that area stays
  uncovered.
- More space between the **Save** button and the dimmed-areas choice in
  **Active party settings**.

## 3.4.1 — 2026-12-20

### Fixed

- In 3.4.0 the fog editor stopped loading maps: a zoom update at start-up
  reached the new party bar before it existed. The editor loads again; a
  browser test now covers the party bar.

## 3.4.0 — 2026-12-20

### Added

- I18 (step 1): **Split party.** The Fog panel has a **Parties** box. Split
  the party into up to three parties, each with its own fog on every map of
  the campaign; a new party knows everything the party it split from knew.
  - One party is active (keys 1, 2 and 3). Fog actions, Undo and door and
    passage reveals are for the active party, and the player screen shows its
    fog. **Reveal all** and **Reset** can apply to every party instead; a
    party's own Reset leaves doors and passages as they are.
  - Your map shows what all parties uncovered, with a circle in each party's
    colour where it is (only you see them). **Move party** sets a party's
    location when it went back.
  - **Join** ends a party; the other party then knows everything both saw.
  - Per party, in labyrinth mode: its own number of areas and dimmed view
    (else the map's). Turning labyrinth mode off keeps each party's map as it
    is; a double-reveal room reverts only once no party has it uncovered.
  - Backups (schema 24) and session checkpoints keep the parties and each fog
    step's party; older backups and checkpoints restore as one party.
  - Party screens, a map per party and scribes follow in later steps.

## 3.3.0 — 2026-12-20

### Added

- I17: **Restore a backup as a new campaign** on the Campaigns page. It
  creates a new campaign, owned by you, from a backup ZIP, with the backup's
  name (plus " (restored)" when that name is taken) or a name you type. No
  existing campaign changes, and a failed restore creates nothing.

## 3.2.1 — 2026-12-19

### Fixed

- With **Players see areas seen before, dimmed** on, the player screen's
  automatic fit and **F** framed only the uncovered areas, cutting off dimmed
  areas around them. The fit now covers the dimmed areas too.

## 3.2.0 — 2026-12-18

### Added

- Turning labyrinth mode off while players see dimmed areas now asks whether
  those areas are hidden (as before) or revealed; revealed, they stay
  uncovered along with the current areas.

## 3.1.0 — 2026-12-18

### Added

- I16: labyrinth mode, per map (Fog panel). Only the last N uncovered areas
  (1–99, default 3) stay uncovered for the players; uncovering one more covers
  the oldest again.
  - Revealing a visible area makes it the newest again.
  - Hide takes an area out; Reveal all lasts until the next reveal; Reset
    starts over.
  - The DM sees areas seen before tinted purple. Players see full fog there,
    or, as an option, those areas dimmed in grey.
  - Turning the mode off keeps the map as it is.
  - Double-reveal rooms can be set to return to their initial look when
    covered (badge ↺); that revert is undoable with Undo appearance change.
- Schema step 23: three map columns and one double-reveal room column. Older
  backups restore with labyrinth mode off.

### Changed

- Checkbox labels that may wrap (`label.check.wrap-check`) stay inside narrow
  panels.

## 3.0.0 — 2026-12-17

Release of the work in 2.0.1 to 2.9.1 for `main`. The changes are listed in
those sections below; this section gives the highlights and what to check
when upgrading.

### Highlights

- Scrying Glass integration through a per-campaign campaign token (I8–I15):
  - linking campaigns by ID
  - creating a battle setup from a room
  - setup changes that show up by themselves (change feed)
  - monsters in the room panel, with live values
  - cleared rooms and encounter history
  - paired checkpoints
  - setup display names
  - an export with monsters and battles
- A campaign background image for the players' blank screen (I7); named areas
  with a battle setup shown in blue (I6).
- Backups move between databases created by early and current versions, and
  a failed inspection or restore names the reason (bug 35).
- Clearer start-up and configuration errors (bugs 32–34); result messages
  that can be closed and do not return on reload.
- A user and technical wiki in `wiki/`.

### Upgrading from 2.0.0

- Python 3.14 or newer is required (the launchers check it).
- New dependency `cryptography` (`pip install -r requirements.txt`).
- The database migrates from schema step 18 to 22 on first start. Back up
  first. Campaign backups made by 3.0.0 have schema 22 and cannot be restored
  by older versions; 3.0.0 restores backups from schema 15 onwards.
- Campaign tokens for Scrying Glass need `scrying_glass.connection_origins`
  in the configuration and a token encryption key of at least 32 characters
  in the environment variable `LG_SECRET_KEY` (see the wiki's deployment
  page). With only campaign tokens, set `scrying_glass.enabled: false`;
  `enabled: true` is the server-wide account and needs `base_url`, `username`
  and a password.
- Scrying Glass features need a Scrying Glass version with integration API v1
  (setup display names need its SG-TODO-046).

## 2.9.1 — 2026-12-17

### Changed

- The e2e journey for a voluntary password change expected `?ok=` in the
  address after saving. Since 2.8.2 the page removes it once the message is
  shown, so the journey now checks the message, the clean `/account` address,
  and that a reload does not show the message again. Run 20261217T175238Z
  failed only on this (58/60).

## 2.9.0 — 2026-12-17

### Changed

- Scrying Glass battle setups are shown by their display name (the name as
  typed in Scrying Glass), falling back to the setup name for Scrying Glass
  versions without display names. This applies to the room panel (hover for
  the setup name), its messages, List rooms, encounter history and the export.
  Rooms are still matched on setup names only.
- **Create battle setup in Scrying Glass** sends the room's own name, so the
  new setup's display name is the room name as written; the setup name is
  the same slug as before. An existing setup is left unchanged and shown with
  its display name.

## 2.8.2 — 2026-12-16

### Fixed

- Red error messages at the top of admin pages could not be dismissed and
  came back on every reload; a faded green message left an empty gap. Error
  messages now have a close button (×), faded success messages are removed,
  and the messages are dropped from the page address after they are shown.

## 2.8.1 — 2026-12-16

### Fixed

- The preview of a checkpoint without a paired Scrying Glass checkpoint (one
  saved while the pairing failed or was not ticked, or an automatic safety
  checkpoint) now says so for connected campaigns: restoring it changes
  Looking Glass only. Before, the page said nothing about Scrying Glass.

## 2.8.0 — 2026-12-16

### Added

- I11: paired checkpoints. With a read-and-write campaign token, saving a
  session checkpoint can also save a Scrying Glass checkpoint of the linked
  campaign (ticked by default); the list marks paired checkpoints. Opening one
  shows Scrying Glass's own preview and offers to restore both. Each side
  reports separately: when Scrying Glass refuses (campaign not active, changed
  since the preview, checkpoint cleaned up), the Looking Glass side still
  succeeds and the page says what happened. Schema step 22 stores the pairing.

## 2.7.2 — 2026-12-16

### Changed

- Container tests build and pull images without any stored registry login, so
  the public Python base image is fetched anonymously. Docker Hub had been
  rejecting the CI runner's own stored login (401, then 429), which blocked the
  Recovery job's container build. The Containerfile is unchanged.

## 2.7.1 — 2026-12-16

### Fixed

- The export option's label was too wide for the room panel, which pushed its
  checkbox outside. It now wraps and reads "Include monsters and battles from
  Scrying Glass".

## 2.7.0 — 2026-12-16

### Added

- I12: cleared rooms. For a campaign connected with a campaign token, a room
  whose latest battle in Scrying Glass ended cleared shows **✓ Cleared** in the
  room panel, is grey in **Show named / unnamed areas** and says "cleared" in
  **List rooms**. The DM can remove the marker for that battle (and show it
  again); a newer cleared battle marks the room again. Cleared state is always
  read from Scrying Glass; only a removed marker is stored (schema step 21).
- I13: encounter history per room in the room panel: outcome, start and end
  time, rounds and defeated foes with XP, newest 20 of the room's battles; and
  a "Battle in progress" line. The export with Scrying Glass details adds an
  Encounter history section per room that saw battles.
- The change feed now also follows battle starts and ends, history changes
  and restored checkpoints.

## 2.6.2 — 2026-12-16

### Fixed

- When the room panel's setup list scrolls, the scrollbar no longer covers the
  end of the monsters' HP values.

## 2.6.1 — 2026-12-16

### Fixed

- Monsters in the room panel were a five-column table too wide for the panel:
  AC and HP broke mid-word and defeated monsters were hard to read struck
  through. Each monster is now two lines (name with HP on the right; species,
  AC and state below), and defeated monsters are dimmed instead of struck
  through. The setup list may grow taller before it scrolls.

## 2.6.0 — 2026-12-16

### Added

- I10: monsters in the room panel. For a campaign connected with a campaign
  token, each matching battle setup shows its monsters read-only (name,
  species, AC, HP, state), defeated ones struck through. The setup loaded in
  Scrying Glass is marked live and read again about every 15 seconds while the
  room stays selected; other setups show saved values.
- **Export with monsters from Scrying Glass** adds a monster table per battle
  setup after each room's notes (up to 100 setups per export).

## 2.5.0 — 2026-12-16

### Added

- Battle setups created, renamed or deleted in Scrying Glass now show up in
  Looking Glass by themselves. For a campaign connected with a campaign token,
  the map editor follows the Scrying Glass event feed (through Looking Glass,
  at most every 15 seconds per campaign). On a setup change, the selected
  room's panel, the named-areas overlay and an open List rooms window update.
  An expired feed position counts as a change. The server-wide account has no
  feed; its answers are still kept for up to a minute.

## 2.4.0 — 2026-12-16

### Added

- I9: **Create battle setup in Scrying Glass** in the room panel. For a named
  room without a matching setup, in a campaign connected with a read-and-write
  campaign token, it creates an empty setup named after the room's slug in the
  linked Scrying Glass campaign (`POST /api/integration/v1/campaigns/{id}/setups`
  with `if_absent`). The panel then shows the match with a notice; List rooms
  and the named-areas overlay show it too. A repeated click reports that the
  setup already exists. Scrying Glass's active campaign, loaded setup, running
  battle and Client Display are never changed.

## 2.3.6 — 2026-12-15

### Fixed

- Bug 35: backups could not move between a database created by an early
  version and a fresh one. Early databases keep three unused `maps` columns
  (`disabled_wall_types`, `viewer_center_enabled`, `viewer_fit_enabled`), and
  restore demanded an exact column match. Backups now leave these columns out;
  restore ignores them in older backups and fills them in where the database
  has them. A wall-type setting kept only in `disabled_wall_types` travels as a
  wall-type settings row; an invalid one is refused.

## 2.3.5 — 2026-12-15

### Changed

- Bug 35: when a backup's columns do not match, the message names the table
  and the columns found only in the backup or only in this server's database
  (at most five each way).

## 2.3.4 — 2026-12-15

### Fixed

- Bug 35: a failed backup inspection or restore only said "invalid,
  incompatible or oversized backup". The message now names the reason (one
  bounded line; file-system errors only by type, never a server path), and the
  server log records it with the traceback at WARNING level.

## 2.3.3 — 2026-12-15

### Changed

- The Scrying Glass campaign connection now follows the published integration
  API v1 (no longer provisional). Scrying Glass's own error messages (for
  example a revoked or expired token, or a token of a campaign whose owner
  changed) are shown to the DM, bounded to one line and never containing a
  token; unusable error bodies fall back to Looking Glass's text.

## 2.3.2 — 2026-12-15

### Changed

- Start-up logs whether Scrying Glass campaign connections are available when
  `scrying_glass.connection_origins` is set: `INFO … available for <origins>`, or
  a WARNING with the reason (for example that the server process does not see
  `LG_SECRET_KEY`). The key itself is never logged.
- The campaign page's "not available" message says that the variable must be
  set in the environment of the running server and that the server must be
  restarted.

### Fixed

- The launcher's check of the virtual environment still accepted Python 3.12
  (rest of bug 34); it now requires 3.14 like everything else.

## 2.3.1 — 2026-12-15

### Fixed

- **Scrying Glass configuration errors** stop start-up with a one-line
  `Configuration error: … scrying_glass: …` message instead of a Python
  traceback (bug 33). `enabled: true` without `base_url` now explains that
  `enabled` is only for the server-wide account and that per-campaign
  connections work with `enabled: false`.
- **Python version checks agree** (bug 34): `run.sh`, `run.ps1`, `run.bat` and the
  launcher required Python 3.12 while `python/main.py` refuses anything older
  than 3.14. All now require 3.14 and say so before creating the virtual
  environment.

## 2.3.0 — 2026-12-15

Minor version: a new, backward-compatible feature.

### Added

- **Per-campaign Scrying Glass connection (I14, Looking Glass side).** Campaign
  page → Settings → **Scrying Glass connection**: paste a Scrying Glass campaign
  token and press **Connect**; **Test connection**, **Replace token** and
  **Disconnect**. The campaigns are then linked by the Scrying Glass campaign
  ID (I8), and room matching (green panel, **List rooms**, blue areas) uses the
  linked campaign. The server-wide account remains the fallback.
- Tokens are stored encrypted (Fernet, key derived from `LG_SECRET_KEY`), never
  sent to a browser or logged, and never copied into backups, campaign copies or
  checkpoints. A restored or copied campaign shows where the original was
  linked and needs a new token; a connected campaign keeps its connection when a
  backup is restored into it.
- **Check campaign** warns about a failed or expired connection.

### Provisional

- The Scrying Glass calls follow the proposed integration API
  (`GET /api/integration/v1/whoami`, `GET /api/integration/v1/campaigns/{id}`).
  They will be aligned with the Scrying Glass project's published API; until a
  Scrying Glass version with campaign tokens exists, **Connect** reports that
  Scrying Glass does not offer the integration API yet.

### Upgrade notes

- New requirement: `cryptography` (installed by `pip install -r requirements.txt`;
  the container image includes it).
- New settings `scrying_glass.connection_origins` (default empty: connecting is
  off) and `scrying_glass.secret_key_env` (default `LG_SECRET_KEY`). Provide the
  key through the service environment and back it up separately.
- Database schema step 20 adds `scrying_glass_connections` and
  `campaigns.scrying_glass_hint`. Campaign backups are schema 20 with an
  optional `scrying_glass_link`; schema 15 to 19 backups still restore.

## 2.2.1 — 2026-12-15

### Fixed

- After uploading or removing a blank screen background, the confirmation
  message is shown: the redirect put the message after the `#campaign-background`
  fragment, where the browser does not send it.
- Campaigns without a background no longer register an empty retirement step
  when they are deleted or restored.

## 2.2.0 — 2026-12-15

Minor version: a new, backward-compatible feature.

### Added

- **Blank screen background (I7).** Campaign page → Settings → **Blank screen
  background**: upload a PNG, JPEG or WebP image that the player screen shows
  while no map is shown, instead of the campaign name and waiting text. The
  whole image is fitted inside the screen on black. **Remove background**
  restores the default waiting screen. Player screens update live; the
  synchronization panel reports them up to date only once the current
  background is displayed.
- The background is included in campaign backups and campaign copies, retired
  (not deleted) when replaced, removed or its campaign deleted, and checked by
  **Check campaign**.

### Upgrade notes

- Database schema step 19 adds four `campaigns` columns; it runs automatically.
- Campaign backups from this version have schema 19 and an optional
  `background.png` entry. Backups from schema 15 to 18 still restore (without a
  background). Older versions cannot restore schema 19 backups.

## 2.1.0 — 2026-12-07

Minor version: a new, backward-compatible feature.

### Added

- **Show named / unnamed areas** marks named rooms that have a battle setup in
  Scrying Glass in blue (I6). Green is named without a setup, red unnamed; the
  legend shows the blue count, or why setups are unavailable when the lookup
  fails. Matching is the same as **List rooms**.

### Changed

- The overlay route is `POST /api/maps/{id}/room-name-overlay` with CSRF
  (previously GET), because it may sign in to Scrying Glass. The response adds
  `battle` and `scrying_glass`.

## 2.0.1 — 2026-12-04

### Fixed

- Console log lines from Uvicorn are labelled `uvicorn` instead of
  `uvicorn.error`. Uvicorn uses that logger name for all its general messages,
  so start-up, shutdown and WebSocket INFO lines looked like errors (bug 32).
  Log levels are unchanged.

## 2.0.0 — 2026-11-29

First numbered release after 1.0.0. Major version because of the breaking
configuration and login changes listed under Upgrade notes.

### Added

- **Version number in the admin header.** The admin portal shows the running
  version (for example `v2.0.0`) after the title, before the DM badge;
  `/healthz` reports the same version.
- **List rooms and Export rooms (I4, accepted).** The Room notes panel has two new
  buttons: a dialog listing the map's named rooms with their notes and
  Scrying Glass battle-setup status, and a Markdown download of all named rooms
  with notes that the room-note import reads back. See
  docs/room-list-and-export.md.
- **End-to-end suite in Chromium and Firefox (I3, accepted).** `tools/run_e2e.sh` runs
  Playwright journeys from `e2e/` against a real local server, stores the
  results in `e2e-results/<timestamp>/`, keeps only the latest set and commits
  and pushes it with `[skip ci]`. See docs/testing.md, "End-to-end suite".
- **Drag wall endpoints in the wall editor (I2, accepted).** In any tool, press the left
  mouse button on an endpoint and drag to move it. Walls meeting at that corner
  move together; hold Alt and press slightly along a wall to move only that wall. Snapping and the image edge
  apply, Escape cancels, each drag is one Undo step, and paired portals keep
  their pairing. Clicks on endpoints and drags elsewhere behave as before.

### Fixed

- **Door and wall lines no longer show hidden-side artwork (bug 30, accepted).** A
  revealed room used to show the full width of its bounding wall strokes, so
  2–3 px of the hidden side's artwork appeared across doorways. Only stroke
  pixels at least one work pixel nearer the revealed room than a hidden one are
  now shown; a wall line shared with a hidden room stays fogged. The room-side
  edge of each wall remains visible, about 1–2 px narrower than before. Walls
  between two revealed rooms are unchanged.
- **Invalid fog colours fail with a clear message (bug 31, accepted).** `fog.fog_color`
  must be a string like `"#rgb"` or `"#rrggbb"` (the `#` is optional). An
  unquoted `#808080` is a YAML comment; the loader now reports the file, key
  and value and suggests quoting. The CLI prints `Configuration error: ...`
  and exits with status 2, without a traceback and before any storage or
  bootstrap write. Structure errors from bug 24 use the same clean output.
- **A completed forced password change continues to the destination (I1, accepted).**
  After a forced change, users go to the page they were heading for (a valid
  local `next` kept from login or from a direct link) or to the portal's start
  page, which opens the map when a player has one campaign. Voluntary account
  changes still return to the account page.

- **Configuration structure is validated before merging (bug 24, accepted).**
  YAML and programmatic overrides must be mappings, and supplied known sections
  must be mappings. Invalid roots/sections produce source-specific errors before
  CLI storage/bootstrap writes. Empty/comment-only and YAML-null documents keep
  defaults; false, 0, empty-string and list roots are rejected. Valid partial
  merges, extension keys, precedence and explicit-file selection are preserved.
  Numeric-range and arbitrary leaf-type validation are outside this change.
- **Malformed multipart CSRF tokens are rejected safely (bug 22, accepted).**
  File-valued csrf_token fields are rejected through the existing Forbidden
  response before token comparison, rather than causing a server error. Valid
  string tokens, header precedence and empty-header form fallback are retained.
  No migration is required.
- **Admin editor state refreshes reject obsolete responses (bug 25, accepted).**
  Map-state reads share request-generation guards with action/state installation.
  Starting an editor action invalidates earlier reads, polling waits while busy,
  and a changed map cache-token identity triggers refresh even with equal fog
  and wall revisions. Tokens identify map incarnations and are not sorted.
- **Admin fog and arrow masks reject obsolete decodes and errors (bug 26, accepted).**
  Returning to an already installed mask invalidates pending loads of another
  mask. Both images must decode and still match the current generation and
  state identity before installation. Superseded errors cannot replace current
  feedback; current failures retain Retry loading map guidance. Wall rendering
  was extracted into a focused module without changing its controls.
- **Login return URLs stay local (bug 20, accepted).** Both successful login
  and already-authenticated login-page visits reject unsafe return targets,
  including slash/backslash and encoded path variants. Accepted local URLs keep
  their original query/fragment representation; excessive or invalid path
  encoding falls back conservatively to /.
- **Login submissions require a same-origin source (bug 21, accepted).** Origin
  must match the receiving portal's scheme, hostname and effective port; Referer
  is a fallback only when Origin is absent. Missing, opaque/null, malformed,
  duplicate and cross-origin source headers are rejected. Existing authenticated
  mutation CSRF protection is unchanged. Test clients were aligned without
  weakening password/session/socket or security rejection assertions.
- **Original-image replacement retains superseded artwork safely (bugs 17/18, accepted).**
  The old original is registered for retirement in the replacement transaction
  instead of being deleted online after commit. Previously selected reader
  paths remain available until coordinated offline collection, and old-file
  unlink failures no longer interrupt post-commit fog invalidation and viewer
  notification. Compatibility checks and failed-new-file cleanup are retained.
- **Explicit configuration selections fail safely (bug 23, accepted).**
  --config and LG_CONFIG require a readable file and reject empty selectors.
  A missing explicit file no longer silently starts with default settings.
  Missing paths, broken links, directories and permission failures stop settings
  loading before CLI storage creation or database migration. Optional default
  discovery and normal setting precedence are retained. Configuration structure
  validation is delivered separately under bug 24 above.
- **Manual map calibration rejects non-finite geometry (bug 16, accepted).**
  NaN/infinite offsets or scales are rejected. Individually finite inputs whose
  wall-coordinate transform overflows are rejected before mutation, cache
  invalidation or notification. Negative finite offsets remain supported.
  The calibration endpoint was extracted into a focused module without changing
  its public URL. No migration or historical data repair is required.
- **Administrator password resets now revoke the target user's sessions
  consistently.** A superadmin who resets their own password keeps only the
  admin session that made the request. Their other admin sessions and all viewer
  sessions are revoked, and their viewer sockets are disconnected after the
  password change is committed. Resetting another user's password continues to
  revoke all of that user's sessions. Rejected resets (invalid CSRF token, too
  short a password or an unknown user) change nothing and do not disconnect
  sockets.

### Upgrade notes

- No database migration is required for these changes.
- Known configuration sections must use mapping syntax such as `server: {}`;
  remove an unwanted section instead of assigning null, false or a list.
  Empty/comment-only and YAML-null whole documents still request defaults.
- Login automation must supply the exact receiving portal Origin. Reverse
  proxies must preserve the external Host/port and trusted external scheme and
  must not strip or manufacture browser source headers. Both source headers
  absent means login is rejected. See [networking and login-origin deployment](deployment/004-3-networking.md#login-origin-protection-and-proxy-trust).
- Superseded original images now consume disk until explicit offline collection.
  Stop all readers and use the installation's configuration before maintenance;
  see [retired artwork maintenance](image-retirement.md).
- Ensure an explicitly configured file is present and readable; remove empty
  LG_CONFIG assignments instead of using them to request defaults.
- After a self-reset, sign in again on other browsers and on the viewer portal.
- Socket disconnect notifications are process-local; other processes observe
  the revocation through their normal session checks. Data already in flight
  cannot be recalled.

### Verification

Bug 24 is accepted and closed by user request on 2026-11-06. The user reported
206 focused configuration tests passing. CI run 42184320542 attempt 1 and the
published full local run both tested `b165a44ca915b04f0a5196373ddece904b558a8c`
and passed all five groups. CI reports Python 1,907 passed plus 29 passed
subtests, JavaScript 35 scripts, browser 172, live 18 and recovery 6, with zero
failures/errors/skips in the reviewed report summaries. Local validators report
1,907 Python cases and the same other-group counts, with zero reported
failures/errors/skips. Evidence publication SHAs and review limits are recorded
in [accepted closure](handover/099-bug-24-config-shapes-2026-11-06.md#accepted-closure-2026-11-06).
All findings 16–29 from the second audit are closed; this is not a claim that
all possible defects or previously documented acceptance gaps are resolved.

Bug 22 is accepted and closed by user request on 2026-11-06. CI run
42177604548 attempt 1 passed all five jobs on
`2e9894386d49310d994cb1ce0b40632e12d5e2f1`, with all 20 multipart CSRF HTTP
cases explicitly passing. The published local all-suite summary for
`54625531e5f469d7c871f80f5ed06333cbdc31ee` records zero test/report exit codes
for all five groups; the user also reported a targeted 20-case local pass.
These are distinct tested revisions. See [accepted closure, evidence locations
and review limits](handover/098-bug-22-multipart-csrf-2026-11-06.md#accepted-closure-2026-11-06).
Parser-level malformed bodies and duplicate-token policy are outside this fix.

Bugs 25/26 are accepted and closed after CI run 42055860962 attempt 1 passed
all five jobs and their report-validation steps on
`2a4a9f9175936b3a01002c84732ba31716a0c2df`. Reviewed report totals: Python/HTTP
1,635 tests, JavaScript 31 scripts, browser 172 tests, live 18 tests and recovery
6 tests, each with zero failures/errors/skipped tests. Evidence is stored at
`8b0a747dc79af96c04f103246817bd5bd35433ae` under
`ci-results-42055860962-attempt-1/`. The JavaScript-only local rerun also passed
31 scripts on that tested source; it is not an all-suite local run of that SHA.
Passing integration coverage does not establish every admin response interleaving
or add server-side stale-context protection to ordinary coordinate actions. See
[accepted closure and evidence limits](handover/091-bugs-25-26-accepted-closure-2026-11-05.md).

Bugs 20/21 are accepted after CI run 42003087572 attempt 1 passed all five jobs
and their report-validation steps on c734226657ee556ff86f42883decc15c8499f389.
The clean local run tested e17fbae2696eda27bed26daebc29a8a8f06747ce; evidence
commit ca93d96f6ecfda0683fc816631def211d2929d13 reports Python 1,593 cases,
JavaScript 28 scripts, browser 172, live 18 and recovery 6, all with zero
reported failures/errors/skips. CI/local tested revisions are distinct. These
results do not assert real nginx/TLS deployment or every browser/proxy topology
was tested. See [accepted closure and historical evidence links](handover/086-bugs-20-21-accepted-closure-2026-11-05.md).

Bugs 17 and 18 are accepted using GitHub Actions run 41906927331, attempt 1,
on tested source `d0375c3cf72058268f79b9fc9fcae28ce8a51818`: overall success and
all five jobs successful, including their report-validation steps. CI evidence
is stored at `240c557b8e77eeabf37128fcd02f4558c08857f0` under
`ci-results-41906927331-attempt-1/`. The full local run tested the same source;
evidence commit `432264823456a9cded97cc633c271765343db1fb` reports Python 1,476
cases, JavaScript 28 scripts, browser 172, live 18 and recovery 6, with zero
reported failures/errors/skips in every group. These counts are from the local
reports, not a separate recount of CI JUnit cases. See
[accepted closure and evidence limits](handover/085-bugs-17-18-accepted-closure-2026-11-04.md).

Bug 23 is accepted using successful GitHub Actions run 41723122486, attempt 1,
on fix commit `5232cc70fbc6816858f4d1b7eedf78a577976e2b` (all five jobs report
success), plus local source `dad8972c40aecfc38147f027c8ff454b7ef31e8c`, evidence
commit `4b06c21ece6644dc46d4043fa72f5358857a79cc`: Python 1,473 cases, JavaScript
28 scripts, browser 172, live 18, recovery 6, with no reported failures/errors
or skips. See [bug 23 accepted closure and evidence limits](handover/082-bug-16-closure-and-bug-23-config-2026-11-03.md#bug-23-accepted-closure-2026-11-04).

Bug 16 was accepted using local source commit
`de227d408e5f143520e38293f2d336dd07dc1a8a`, evidence commit
`66902ef76a88b010aaa5aae768625c461d7b9733`: all five groups passed with no
reported failures/errors or skips (Python 1,445, JavaScript 28 scripts, browser
172, live 18, recovery 6). This is local WSL2/Podman evidence, not a new CI run.
See [the bug 16 closure record](handover/082-bug-16-closure-and-bug-23-config-2026-11-03.md#bug-16-accepted-and-closed).

Bug 19 was verified by GitHub Actions run 41672983791 (Python / HTTP:
1,392 passed, 29 subtests passed; JavaScript, browser, live and recovery jobs
succeeded). See [the accepted closure](handover/079-bug-19-accepted-closure-2026-11-03.md).
