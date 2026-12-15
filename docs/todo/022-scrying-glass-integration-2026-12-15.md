# I8–I13. Scrying Glass integration (2026-12-15)

- Status: open improvements, requested by the user on 2026-12-15. Not bugs.
- Dependency: every item needs the Scrying Glass integration API described in
  [the Scrying Glass prompt](023-scrying-glass-integration-prompt-2026-12-15.md).
  The Looking Glass work starts once that API is available, and I8 comes
  first because the other items build on it.
- Rejected by the user on 2026-12-15:
  - selecting a battle setup automatically when a room is revealed,
  - highlighting a room when its setup is loaded in Scrying Glass,
  because a battle can move into rooms that were not revealed yet.

## Current behaviour (2026-12-15)

- Optional, read-only lookup (`scrying_glass` configuration, one server-side
  account with username and password). Looking Glass signs in through
  Scrying Glass's `/login` form and reads `GET /api/campaigns`, cached for up to
  60 seconds.
- Campaigns are matched by exact display name. Setups are matched to rooms by
  the room name in slug form, either exactly or followed by `-<suffix>`.
- Results appear in the green panel when a room is selected, in **List rooms**
  and as blue areas in **Show named / unnamed areas**. Looking Glass never
  writes anything to Scrying Glass.

## I8. Link campaigns by ID

- A Looking Glass campaign setting selects the Scrying Glass campaign from the
  campaigns the integration account may use. The link is stored by Scrying
  Glass campaign ID. Renaming either campaign keeps the link.
- While a campaign has no link, the exact-name match stays as a fallback. The
  setting shows which campaign the fallback found, and a broken link (deleted
  campaign, lost access) is shown and reported by **Check campaign**.
- Authentication moves to a Scrying Glass integration token
  (`scrying_glass.token` / `token_env`). The username and password mode stays
  only for the existing read-only lookup.
- Campaign backups and copies: decide whether they keep the link. The expected
  answer: backups do, copies ask.

## I9. Create setup from room

- In the room panel, for a named room without a matching setup, a button
  **Create battle setup in Scrying Glass** creates an empty setup named after the
  room's slug in the linked campaign.
- It shows the created name, refreshes the match panel, **List rooms** and the
  blue overlay, and tolerates "already exists" (a repeated click).
- It must not change the active Scrying Glass campaign, the encounter that is
  running, or the Client Display.

## I10. Monsters in the room panel

- For a room with matching setups, the room panel lists each setup's monsters
  read-only: name, species, AC, HP / max HP, and alive or defeated. For the
  setup loaded in Scrying Glass the values are live; otherwise they are the
  saved values.
- **Export rooms** can include the monster table per room.
- DM-only: never on the player portal.

## I11. Paired checkpoints

- Saving a Looking Glass session checkpoint can also save a Scrying Glass
  checkpoint of the linked campaign. This is an option, on by default when a
  link exists. The Scrying Glass checkpoint ID, time and setup are stored with
  the Looking Glass checkpoint.
- The checkpoint list shows the pairing. Restoring offers "also restore the
  Scrying Glass checkpoint", with Scrying Glass's own preview and confirmation.
- A failure on one side never blocks or rolls back the other side silently: the
  result page says what was and was not saved or restored.
- Scrying Glass checkpoints only exist for the active campaign's working
  encounter. When the linked campaign is not active, the pairing is skipped
  with a message.

## I12. Cleared rooms

- When a battle of a setup that matches a room ends with every hostile monster
  defeated, the room is marked **cleared** on the DM map. The marker is DM-only:
  for example a badge, plus a fourth colour (grey) in **Show named / unnamed
  areas**.
- The marker follows the latest battle of the room's setups. A later battle
  that does not end cleared removes it, and the DM can clear the marker by hand.
- Updates arrive through the Scrying Glass event feed (polling, no inbound
  connection to Looking Glass required).

## I13. Encounter history per room

- The room panel lists the battles fought with the room's setups: start and
  end time, rounds, outcome (cleared, ended, in progress) and the foes defeated
  (with XP when available).
- Read-only, DM-only. **Export rooms** can include it.

## Open questions

- Polling interval for the event feed (proposed: 15 seconds while a DM editor
  of the linked campaign is open, otherwise none).
- Whether cleared markers are stored in Looking Glass (in campaign backups and
  checkpoints) or always derived live from Scrying Glass. Proposed: derived
  live, with a cached copy, so restoring Looking Glass state never disagrees
  with Scrying Glass.
