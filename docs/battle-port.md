# Battle screen (battle port, default 5200)

A third portal next to the admin (5000) and viewer (5100) ports. It is a
player screen meant for a second display at the table, such as a screen that
shows only the room where a fight takes place.

## What it shows

- It starts **blank** (black).
- When the DM **double-clicks a revealed room** in the fog editor, the battle
  screen shows **only that room**, fitted to the screen ("zoomed out as much as
  possible", like the viewer's room zoom). Everything outside the room, even
  revealed neighbouring rooms, is fog-coloured. The image is the same
  server-composited player image (fog colour, feathering, door arrows), cropped
  to the room with a small margin.
- Double-clicking **the same room again** zooms out: the battle screen goes blank.
  Double-clicking **another revealed room** switches to that room.
- The **Clear battle screen** button (fog editor, Players panel) blanks it.
- It also goes blank when the DM shows another map, presses **Blank**, restores a
  session checkpoint, deletes the campaign, changes the map's walls or image, or
  hides the room.
- Revealing or hiding *other* areas keeps the room on screen (the image refreshes,
  for example when a door arrow changes).
- Double-clicking a hidden area does nothing to the battle screen.

The DM double-click still zooms the player screens on the viewer port as before.
Players cannot change what the battle screen shows; their own double-clicks on
the viewer port stay local to their screen.

The battle screen state is kept in memory: after a server restart the battle
screen is blank until the DM double-clicks a room again.

## Access

Same accounts, login, campaign assignment, forced password change, session and
revocation rules as the viewer port (it uses the viewer session; a player
signed in on 5100 in the same browser is also signed in on 5200). Open
`http://<host>:5200`; with one campaign it opens that campaign, otherwise a
campaign picker. The admin dashboard and campaign pages have a
**Battle screen ↗** link.

Battle screens are not counted as player screens (the "player screens
connected" count and the viewer synchronization panel only count the viewer
port). The toast after a DM double-click reports both, for example
"Zoom command sent to 2 viewer screens. Room shown on 1 battle screen."

## Configuration

| Setting | Default | Environment |
|---|---|---|
| `server.battle_port` | `5200` | `LG_BATTLE_PORT` |

The admin, viewer and battle ports must be three different ports; the
configuration is rejected otherwise. Open the port in the firewall like the
viewer port (for example `firewall-cmd --permanent --add-port=5200/tcp`), publish
it for containers (`-p 5200:5200`; the Containerfile exposes it) and, behind a
reverse proxy, forward it like the viewer port, including WebSocket upgrades
for `/ws/`.

## HTTP API (battle port)

All routes require a player session for a campaign the user may view
(otherwise 401, or 404 for a campaign that is missing or not assigned).

| Route | Result |
|---|---|
| `GET /` | Campaign picker (redirects to the only campaign) |
| `GET /c/{campaign_id}` | Battle display page |
| `GET /api/c/{campaign_id}/battle` | `{"ok", "campaign", "focus": null \| {"version", "map", "image_url"}}`, no-store |
| `GET /api/c/{campaign_id}/battle-image?v=` | Cropped room image (viewer image format); 400 for a stale `v`, 404 when blank |
| `WS /ws/c/{campaign_id}` | Live updates: `refresh` and `battle-focus` messages; `ping` → `pong` |

Admin port additions:

| Route | Result |
|---|---|
| `POST /api/maps/{map_id}/viewer-zoom` | Unchanged request; the response adds `"battle": "zoomed" \| "cleared" \| null` and `"battle_screens"` |
| `POST /api/campaigns/{campaign_id}/battle/clear` | CSRF; campaign managers. `{"ok", "cleared", "battle_screens"}` |

`/healthz` on every port now also reports `"display"` (`admin`, `viewer` or
`battle`); the battle port reports `"entry": "viewer"` because it uses viewer
sessions.
