# I8–I14. Scrying Glass integration (2026-12-15)

- Status: open improvements, requested by the user on 2026-12-15 (I14 added
  the same day). Not bugs.
- Dependency: every item needs the Scrying Glass integration API described in
  [the Scrying Glass prompt](023-scrying-glass-integration-prompt-2026-12-15.md).
  The Scrying Glass project published it on 2026-12-15:
  [API v1 summary](024-scrying-glass-integration-api-2026-12-15.md). Notes for
  the items: setups have IDs; checkpoints keep the 50 newest (a pairing can
  disappear, 404); battles have outcomes `cleared`, `ended`, `interrupted`,
  `running` and may be `estimated`; captured and turned foes count as overcome. I14 and I8 come
  first, together, because the other items build on them.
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

## I14. Per-campaign connection by token

The connection to Scrying Glass is set **per Looking Glass campaign** instead of
one server-wide account.

- In Scrying Glass, the campaign owner creates a **campaign token** for one
  Scrying Glass campaign (read, or read and write).
- In Looking Glass, campaign page → Settings → **Scrying Glass connection**: the
  DM pastes that token and presses **Connect**.
  - Looking Glass calls the token's `whoami` and shows the connected Scrying
    Glass campaign (name, ID), the scopes and the expiry.
  - It stores the token and the campaign ID with the Looking Glass campaign.
  - **Test connection**, **Replace token** and **Disconnect** are also
    available.
- The token is write-only in the UI: after saving it is never shown again, sent
  to a browser, written to logs, or included in campaign backups, copies or
  checkpoints. Store it encrypted at rest with a key from the server
  configuration or environment (for example `scrying_glass.secret_key_env`).
  Without a key, refuse to store tokens rather than storing them in plain text.
- Backups, restores and copies (decided by the user on 2026-12-15): **a new token
  must be used.**
  - A restored campaign backup or a campaign copy is not connected, even when
    the source was. The token never leaves the campaign it was pasted into.
  - The settings may show which Scrying Glass campaign the source was linked to,
    as a hint, with **Connect** asking for a new token.
  - Restoring a backup into a campaign that is connected keeps that campaign's
    own connection and token; the backup does not replace or remove it.
  - Reason: a copy is a separate campaign (often for another group), and a
    backup can travel to another installation. Each must be connected
    deliberately, with its own token that can be revoked separately.
- The Scrying Glass server address:
  - The operator configures the allowed Scrying Glass origins in `config.yaml`,
    usually one, and a campaign may only connect to one of them.
  - A DM must not be able to make the Looking Glass server contact arbitrary
    addresses.
  - The existing TLS verification, no redirects, no proxies, timeouts and
    response size limits apply.
- Rights: only users who may manage the Looking Glass campaign (its DM, or a
  superadmin) can connect, replace or disconnect it.
- Errors from Scrying Glass (401 revoked or expired, 403 missing scope, 409
  campaign not active) are shown to the DM in plain words. A connection whose
  token stopped working is marked broken in the settings and in **Check
  campaign**.
- Compatibility: the existing server-wide `scrying_glass` account
  (username/password) and name matching stay as a fallback for campaigns
  without a token. When both exist, the campaign token wins.
- I8 (link by ID) follows directly from this: the token determines the
  linked campaign.

## I8. Link campaigns by ID

- The link is made through the campaign's token (I14): the token belongs to
  one Scrying Glass campaign, and Looking Glass stores that campaign's ID.
  Renaming either campaign keeps the link.
- While a campaign has no link, the exact-name match stays as a fallback. The
  setting shows which campaign the fallback found, and a broken link (deleted
  campaign, lost access) is shown and reported by **Check campaign**.
- Room matching (green panel, **List rooms**, blue overlay) uses the linked
  campaign's setups when a token is connected.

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
- Updates arrive through the Scrying Glass event feed of the campaign's
  connection (polling, no inbound connection to Looking Glass required).

## I13. Encounter history per room

- The room panel lists the battles fought with the room's setups: start and
  end time, rounds, outcome (cleared, ended, in progress) and the foes defeated
  (with XP when available).
- Read-only, DM-only. **Export rooms** can include it.

## Decisions

- 2026-12-15: backups, restores and campaign copies never carry a token; a new
  token must be used (see I14).
- 2026-12-16: the event feed is polled about every 15 seconds while a DM map
  editor of a token-connected campaign is open, otherwise not (2.5.0).
- 2026-12-16: cleared markers are derived live from Scrying Glass's battle
  history (cached, refreshed through the event feed); only the DM's removal
  of a marker for one battle is stored, outside backups and copies (2.7.0).

## Open questions

None; both earlier questions are answered under Decisions.
