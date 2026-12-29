# SPEC-011: Map passages

Passages connect points on different maps of the same campaign (stairs, a
ladder, a hole, a magic portal, a climb). The DM travels the party through them.

## Behaviour

- The **Map passages** panel appears when the campaign has at least two maps.
  **Add passage endpoint** then a click places one (Escape cancels).
- An endpoint has a DM name, optional **player label**, type (Stairway S, Ladder
  L, Hole/drop H, Portal P, Climb C, Custom X: the marker letter only), designed
  **visibility** (Discovered, Secret, Admin-only), designed **availability**
  (Usable, Blocked, DM approval required; Climb defaults to approval), an
  optional destination endpoint, an **arrival policy** and DM notes. Positions
  are in original-image pixels (**Pick / move location on map** or X/Y).
- **Create destination endpoint…** opens the destination map in a new tab;
  **Reload destinations** then lists it. **Create return connection** adds the
  reverse route (never overwriting one that leads elsewhere).
- Connections are one-way; each endpoint has at most one outgoing route; several
  may share a destination; a return route is separate and survives changes to
  the other.
- **Session state** (current visibility and availability, or "Use authored
  setting") saves separately from the configuration (**Update session state**
  vs **Save configuration**), each with its own unsaved status; a new endpoint
  is saved before its state can be set. **Reset passage session states**
  restores the design; fog resets never touch passage states.
- **Inspect destination** opens the destination map for the DM only.
- **Travel** moves every player screen of the campaign to the destination map.
  **Travel…** previews the destination, arrival policy, current state and how
  much the arrival reveals; a secret, blocked or approval-only passage needs a
  one-trip approval tick (it does not discover or unblock it). Arrival
  policies: **Preserve destination fog**, or **Reveal destination area** (an
  endpoint on a wall cannot reveal; a large arrival, the leak warning, a map
  without walls or 50% or more of the image, needs an extra confirmation).
- Travel uses the saved configuration and state, checks nothing changed since
  the preview, never travels twice for a repeated request, and is never
  triggered by clicking a marker.
- **Players** see markers of discovered endpoints in revealed areas, clipped to
  the fog, with player labels (**Show map passage markers (viewer)**, **Show
  passage labels (viewer)**, per map, on by default). Secret and admin-only
  endpoints never appear; players receive no destinations, names or notes.
- DM map: secret endpoints purple, admin-only grey, broken links outlined red.
- Deleting an endpoint or map leaves routes to it broken (never rerouted); the
  campaign page and readiness check list them. Replacing a map image does not
  move endpoints. Endpoints are stored in the database (not in wall files) and
  in backups.

## Sources

- [Map passages](../../wiki/user/map-passages.md)
- [docs/Passages.md](../Passages.md), [docs/travel-approval.md](../travel-approval.md)
