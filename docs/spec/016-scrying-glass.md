# SPEC-016: Scrying Glass integration

A campaign can be linked to a campaign in Scrying Glass, the encounter manager,
so rooms find their battle setups, monsters and battles there.

## Behaviour

- **Connecting:** in Scrying Glass the campaign owner (or a superadmin) creates
  an integration token (**Read only** or **Read and write**, optional expiry).
  In Looking Glass, **Settings → Scrying Glass connection** takes the server and
  the token; Looking Glass shows the linked campaign (name, ID, server, token
  name, permissions, expiry, connected and last checked). The link is by ID, so
  renaming either campaign keeps it.
- **Test connection**, **Replace token** and **Disconnect** (deletes the stored
  token). The token is encrypted on the server, never shown again, never sent
  to a browser, and never in backups, copies or checkpoints: a restored backup
  or a copy shows the original link and needs a new token; restoring into a
  connected campaign keeps its connection.
- Scrying Glass messages (revoked or expired token) are shown as written. An
  owner change in Scrying Glass revokes its tokens. A broken connection shows in
  the section and in Check campaign. Connecting needs the operator's allowed
  origins and encryption key; otherwise the section says what is missing.
- **Server-wide account** (optional, configuration): used for campaigns without
  a token, matched by exact campaign name; read only, no change feed.
- **Setup lookup:** selecting a named room shows matching battle setups in a
  green panel. A setup matches when its setup name is the room name as a slug,
  or that slug followed by a hyphen and a suffix ("04 - Silent room" matches
  `04-silent-room` and `04-silent-room-5-players`). Display names are shown
  everywhere. The lookup only reads.
- **Updates:** for a connected campaign the editor follows Scrying Glass's change
  feed about every 15 seconds while open (at once when the tab becomes visible):
  the room panel, the named/unnamed overlay and List rooms update. The
  server-wide account keeps answers for up to a minute.
- **Monsters** (campaign token): each matching setup lists its monsters
  read-only (name, HP, species, AC, state; defeated dimmed), up to eight setups
  per room; the setup loaded in Scrying Glass is live, re-read every 15 seconds.
- **Cleared rooms and encounter history** (campaign token): **✓ Cleared** when
  the room's latest battle ended cleared (grey in the overlay, "cleared" in List
  rooms), **Remove cleared marker** / **Show cleared marker** (the removal is the
  only thing stored in Looking Glass), **⚔ Battle in progress**, and the newest
  20 battles (outcome, times, rounds, defeated foes and XP; "estimated" for
  reconstructed ones; the newest 200 battles of the campaign searched).
- **Creating a battle setup** (Read and write token, no matching setup):
  **Create battle setup in Scrying Glass** creates an empty setup named after
  the room; never a second one for a matching room; it never changes Scrying
  Glass's active campaign, loaded setup, running battle or client display.
- **Export** can include monsters, battle setups and encounter history
  ([SPEC-013](013-room-notes.md)); **paired checkpoints**
  ([SPEC-014](014-search-readiness-and-checkpoints.md)).
- Everything from Scrying Glass is DM-only; the player portal never shows it.

## Sources

- [Campaigns and maps: Scrying Glass connection](../../wiki/user/campaigns-and-maps.md#scrying-glass-connection)
- [Room notes: Scrying Glass setup lookup](../../wiki/user/room-notes.md#scrying-glass-setup-lookup)
- [Configuration: scrying_glass](../../wiki/technical/configuration.md#scrying_glass), [Deployment: Scrying Glass connections](../../wiki/technical/deployment.md#scrying-glass-connections)
- [docs/scrying-glass.md](../scrying-glass.md)
