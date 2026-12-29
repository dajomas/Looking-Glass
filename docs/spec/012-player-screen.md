# SPEC-012: Player screen

Players watch the campaign on the viewer portal: a server-rendered fogged
image that updates live, with a local camera and DM-controlled zoom.

## Behaviour

- After sign-in a player sees their campaign, or a list when they have several.
  Meant for full screen on a table display; works on any device.
- While no map is shown: the waiting screen (campaign name and "The Dungeon
  Master is preparing the scene…", or the campaign background fitted without
  cropping). Otherwise the fogged image of the active map, with door arrows and
  passage markers when the DM allows them.
- Live updates: the server pushes a notice on every visible change and the
  screen loads the new image; a 40-second check is the safety net. Fast fog
  changes (live eraser strokes) keep showing each image that arrives.
- A HUD at the bottom fades when idle: map name, loading state, a live-connection
  dot, **Fit** (⊡), **Fullscreen** and a link to the campaign list.
- **Camera:** drag or pinch pans; wheel or pinch zooms; **Fit** or F shows all
  revealed areas; a double-click (double-tap) on a revealed room zooms to it,
  again goes back. On a new image the screen frames all revealed areas with a
  margin; a fully fogged map shows whole. A room zoom ends when a new area is
  revealed; changes that reveal nothing new keep it. Hidden areas ignore
  double-clicks; the camera is local and never reveals anything.
- **DM-controlled zoom:** a DM double-click on a revealed area zooms every
  connected screen of the campaign to that room (or back to the overview);
  the DM is told how many screens it reached. Only on the shown map; not stored
  or replayed for later connections.
- **Synchronization status** (campaign page and Players panel, refreshed about
  every 5 seconds, DM and superadmins only): Connected, Loading, Up to date,
  Display failed, Disconnected / reconnecting (no contact for over 65 seconds).
  One row per browser tab with account and connection id; closed connections
  stay 90 seconds; held in memory, empty after a restart.
- **Connection:** reconnects by itself with increasing delay (up to 15 seconds).
  When the session ends, the account is deactivated, its password is reset or it
  is removed from the campaign, the connection closes within about 15 seconds.
- Party screens show a party's own map and fog while the party is split
  ([SPEC-009](009-split-party.md)).

## Sources

- [The player screen](../../wiki/user/player-screen.md)
- [Controls reference: Player screen](../../wiki/user/controls-reference.md)
