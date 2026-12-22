# I22: player image during live strokes and wall lines, version 3.11.1 (2026-12-22)

## Ctrl+drag still not live (reported on 3.11.0, with the server log)

The log showed every `GET /api/c/{id}/image?v=…` answered with 400. The viewer
reads `/state`, then asks for `image?v=<version>`; the image endpoint refused
any `v` other than the current display version, before and after rendering.
During a live stroke the fog version moves on every 300 ms, so by the time the
image request arrived (and again after rendering) it no longer matched. The
mocked browser tests of 3.10.0 and 3.11.0 never reached this server check.

`web/viewer/api.py` now splits a display version into its scene
(`map:incarnation-walls`, plus `@p<party>` for a party screen) and its fog
version (`_scene_and_fog`, `_fog_moved_on`):
- Before rendering: a `v` of the same scene with an older or equal fog version
  is accepted; the **current** fog is rendered (never the requested older one).
  A newer, unparsable or other-scene `v` is refused as before.
- After rendering: the image is sent if the scene is unchanged (only the fog may
  have moved on); a blank screen, another map, new artwork, changed walls or a
  revoked viewer are refused as before.
- The response carries `X-Display-Version` (the version rendered). The viewer
  keeps labelling the image with the version it asked for and its next refresh
  (already queued by the newer fog change) brings the newest.

Tests (`test_fog_response_web.py`): the post-render test now covers walls,
blank, revoke (refused) and fog (accepted);
`test_an_older_fog_version_gets_the_current_fog` checks that the current fog is
rendered and that a future or other-walls version is refused.

## Fog lines along walls after "Uncover entire area" (screenshot 2026-12-22)

Walls between two uncovered areas show completely when both are revealed in
one `_labels_mask` call. A free-hand area's strokes were clipped with
`_labels_mask({that area})`, which treats every neighbour as hidden, and the
ordinary areas with `_labels_mask(visible - free-hand)`, which treats the
free-hand area as hidden. Each side therefore got only its half of the wall,
minus the safety margin of bug 30, leaving a line that neither claimed.

`_freehand_mask` now clips each stroke to its area plus every wall pixel within
`thickness + 2` (8-connected) of it, never another interior, and then intersects
the result with `_labels_mask(all visible areas)`. A wall towards an uncovered
area shows completely, a wall towards a hidden area keeps its margin, exactly
as for ordinary reveals. Test:
`test_uncovering_a_whole_area_shows_its_walls_like_a_reveal` compares the mask
of an area uncovered with the eraser with that of an ordinary reveal, with no,
one and two uncovered neighbours (equal pixel for pixel; also checked by hand at
four work resolutions and with a door). The viewer cache tag is now
`fog-cache-v5-freehand-walls`, so cached player images are made again.
