# I7. Campaign background image for the blank player screen (2026-12-12)

- Status: closed 2026-12-15 (accepted by the user after a live test); implemented in 2.2.0, see handover record 113. Requested by the user on 2026-12-12. Not a bug.
- Request: in the campaign definition, add an option to upload a background
  image that is shown when the players are shown a blank screen.

## Current behaviour (2026-12-12)

- With no active map (**Blank**, **Blank viewer screen**, or before any map is
  shown), the player screen shows a waiting screen: the campaign name and
  "The Dungeon Master is preparing the scene…" on the plain page background
  (`web_html/viewer/display.html`, `static/js/viewer_display.js`).
- The campaign settings form (`web_html/admin/campaign.html`, Settings) holds
  name, description and, for superadmins, the owner. Campaigns have no images
  of their own; all artwork belongs to maps.

## Open questions for implementation

- Whether the campaign name and waiting text stay visible over the image.
- How the image is fitted (cover, contain) on the player screen.
- Whether campaign backups, duplicates and readiness checks include it
  (expected: yes, like map artwork).
