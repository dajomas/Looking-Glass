# The player screen

Players use the viewer portal (port 5100 by default). After signing in they see
the campaign they are assigned to, or a list to pick from when there are
several. The page is meant to run full screen on a table display, but it works
on any device.

## What is shown

- While no map is shown, a waiting screen with the campaign name: "The Dungeon
  Master is preparing the scene…", or the campaign's
  [background image](campaigns-and-maps.md#blank-screen-background) when the DM has set one. The background
  is fitted inside the screen without cropping.
- Otherwise the fogged image of the active map, rendered by the server: the
  revealed rooms, fog everywhere else, and, if the DM allows them, door arrows
  and passage markers with labels.

The screen updates live: whenever the DM reveals, hides, switches maps or
changes something visible, the server pushes a notice and the screen loads the
new image. As a safety net it also checks every 40 seconds.

A small control bar (HUD) at the bottom fades out when idle. It shows the map
name, the loading state, a dot that is lit while the live connection is up,
**Fit** (⊡), **Fullscreen** and a link back to the campaign list.

## Camera

| Action | Effect |
|---|---|
| Drag, or pinch on touch screens | Pan |
| Mouse wheel, or pinch | Zoom |
| **Fit** button or F | Show all revealed areas |
| Double-click (or double-tap) a revealed room | Zoom to that room |
| Double-click the same room again | Back to all revealed areas |

When the image changes, the screen frames all revealed areas together, with a
small margin. A fully fogged map is shown whole. Zooming to a room is undone
automatically when a new area is revealed, so players do not miss it. Changes
that reveal nothing new (arrow colours, locks, hiding another room) keep the
current room zoom.

Hidden areas do not respond to double-clicks, and the camera can never reveal
anything. The camera is local to each screen.

## DM-controlled zoom

A double-click on a revealed area in the DM's fog editor sends a zoom command
to every connected player screen of the campaign. Each screen zooms to that
room, or back to the overview if it already shows that room. The DM's own view
does not move. The map must be the one shown to players. The DM gets a message
with the number of screens the command reached ("No viewer screens are
connected" when there are none). Commands are not stored: a screen that
connects later does not replay them.

## Synchronization status

The campaign page and the editor's **Players** panel list the connected player
screens, refreshed about every five seconds:

| Status | Meaning |
|---|---|
| Connected | The screen is connected but has not reported a displayed image yet |
| Loading | The screen is loading the current image, or still shows an older one |
| Up to date | The screen reports that it shows the current image (or the waiting screen with the current background) |
| Display failed | Loading or decoding the image failed; the previous image may still be visible |
| Disconnected / reconnecting | No contact for more than 65 seconds, or the connection closed |

Each browser tab is its own row with the account name and a short connection
id; a closed connection stays listed for 90 seconds. "Up to date" is what the
browser reports; it cannot see whether the display is switched on. A tab in the
background may show as reconnecting because browsers slow down its timers. The
list is held in memory and starts empty after a server restart. Only the
campaign's DM and superadmins see it.

## Connection and sign-out

If the connection drops, the screen reconnects by itself with an increasing
delay (up to 15 seconds). If the player's session ends, the account is
deactivated, its password is reset or it is removed from the campaign, the live
connection is closed within about 15 seconds and the screen stops receiving
images.
