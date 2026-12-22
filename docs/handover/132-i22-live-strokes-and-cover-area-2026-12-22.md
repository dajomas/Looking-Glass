# I24 party colours (3.10.1); I22 live strokes and Cover current area (3.11.0), 2026-12-22

## I24: party colours, 3.10.1

The user chose different party colours (not another marker shape).
`parties.SLOT_COLOURS` is now coral `#ff6b6b`, lavender `#b197fc`, lime
`#8bd450`: light enough for the markers' dark numbers, and apart from the amber
double-reveal badge, the cyan travel badge and the purple labyrinth tint.
Colours come from the slot at runtime, so existing campaigns change with it.
See [TODO 031](../todo/031-party-marker-colours-2026-12-22.md), which has a
comparison image.

## I22: Ctrl+drag still not live on player screens (reported on 3.10.0)

3.10.0 let a refresh that a newer one overtook still show its image, but
`viewer_display.js` dropped a refresh as soon as a newer one started while it
was still waiting for `/api/c/{id}/state`. That request computes the fog for the
new version, which on a real map takes longer than the 300 ms between live
updates, so every refresh was dropped before it reached the image.

Now, in `viewer_display.js`:
- After the state response and its JSON, a refresh stops only when a newer
  refresh is already on screen (`generation < shownGeneration`), as after the
  image decode since 3.10.0. Older responses therefore still never replace a
  newer screen.
- WebSocket refresh notices go through `requestRefresh()`: with no refresh
  running it starts one; otherwise it schedules one more, which starts when the
  running ones finish, or one second after the last start if they hang (so a
  stuck request is still overtaken). This keeps the server from getting a new
  state and image request every 300 ms per screen.

Test: `browser/test_viewer_delayed_responses.py::test_the_screen_keeps_up_when_changes_come_faster_than_it_loads`
delays every state response by 400 ms and sends a change every 200 ms; at least
three intermediate states must show while the changes continue. It fails on
3.10.0 (nothing shows until the end) and passes now. The older delayed-response
tests still pass.

## I22: Cover current area, 3.11.0

A second button in the Eraser menu, after **Uncover entire area**: a `paint`
stroke with shape `area` at the active party's location
(`freehand_state.active`), disabled while the active party is not in a
free-hand area. The API already accepted `paint` with `area`.
