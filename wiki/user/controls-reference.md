# Controls reference

## Fog editor (admin)

### Map navigation

| Input | Action |
|---|---|
| Right-drag, middle-drag, or Space + drag | Pan |
| Mouse wheel, pinch | Zoom |
| F, or the ⊡ button | Fit the map |
| + / − buttons | Zoom in / out |

The browser's context menu is suppressed over the map. A pointer that moves more
than 5 pixels is a drag, not a click.

### Clicks on the map

| Input | Action |
|---|---|
| Left click / tap on an area | Reveal or hide it, per the selected mode (after 400 ms) |
| Stationary right-click on an area | The opposite of the selected mode, immediately |
| Double-click on a revealed area | Zoom the player screens to it ([DM-controlled zoom](player-screen.md#dm-controlled-zoom)) |
| Click on a door or portal arrow | Reveal through the passage (ordinary and unlocked) |
| Double-click on a locked / unlocked arrow | Unlock / lock |
| Double-click on a secret arrow | Discover it |
| Ctrl + left click in a room with a 2 or ↗ badge | Reveal its true appearance / travel to its destination ([Double reveal](double-reveal.md)) |
| Click on a passage marker | Open the endpoint dialog |

Arrow and passage gestures take priority over area clicks. Two clicks count as
a double-click within 400 ms and 12 screen pixels.

Modes that change what a click does:

| Mode | Left click |
|---|---|
| **Select room (fog unchanged)** | Select the room for notes |
| **Select double-reveal room (fog unchanged)** | Select the room for double-reveal configuration |
| **Add passage endpoint** / **Pick / move location on map** | Place the endpoint (Escape cancels) |

### Keyboard

| Key | Action |
|---|---|
| R | Reveal mode |
| H | Hide mode |
| Ctrl+Z | Undo the last fog action |
| F | Fit the map |
| Ctrl+K / ⌘+K | Search the campaign |
| Escape | Cancel placement or close a dialog |

Shortcuts do not fire while you type in a field.

## Wall editor

| Input | Action |
|---|---|
| Left click | Use the selected tool (Add, Remove, Change type, Edit) |
| Right-click or Ctrl + left click on a wall | Open the Edit dialog |
| Left-drag from an endpoint | Move the endpoint and the walls joined to it |
| Alt + left-drag from an endpoint | Move one wall's endpoint only |
| Drag elsewhere, right-drag | Pan |
| Mouse wheel | Zoom |
| F | Fit |
| Escape | Cancel a pending wall start or an endpoint drag; close a dialog |
| Ctrl/Cmd+Z, Ctrl/Cmd+Shift+Z | Undo, redo |

Portal dialogs: drag the title bar, or focus it and use the arrow keys (10
pixels; Shift for 50 pixels). **Center** recentres them.

## Player screen

| Input | Action |
|---|---|
| Drag, pinch | Pan |
| Mouse wheel, pinch | Zoom |
| Double-click / double-tap on a revealed room | Zoom to it; again to return to all revealed areas |
| F, or the ⊡ button | Show all revealed areas |

Two taps count as a double-tap within 400 ms and 12 screen pixels.
