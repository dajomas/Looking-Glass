# Map passages

Map passages connect positions on different maps of the same campaign:
stairs between floors, a ladder, a hole to a lower level, a magic portal, a
climb. Unlike walls and portals they are points, not boundaries, so they can be
placed anywhere in a room.

The **Map passages** panel appears in the fog editor when the campaign has at
least two maps.

## Endpoints

1. Open **Map passages** and press **Add passage endpoint**, then click the map.
   Escape cancels.
2. In the dialog enter:
   - the DM name and an optional **player label** (shown to players),
   - the type: Stairway (S), Ladder (L), Hole/drop (H), Portal (P), Climb (C) or
     Custom (X); the letter appears on the marker,
   - the designed **visibility**: Discovered, Secret or Admin-only,
   - the designed **availability**: Usable, Blocked or DM approval required
     (Climb defaults to DM approval),
   - the destination map and endpoint (optional; an endpoint without one is
     valid, for example as an arrival point),
   - the **arrival policy** (see Travel below),
   - DM notes.
3. Press **Save configuration**.

Click a marker on the map, or its entry in the panel, to open it again. **Pick /
move location on map** or the X/Y fields move it; coordinates are pixels of the
original image.

To create the other end, select the destination map and press **Create
destination endpoint…**. This opens that map in a new tab; create and save the
endpoint there, return, press **Reload destinations** and select it. Tick
**Create return connection** to add the reverse route as well (it refuses to
overwrite a destination that already leads somewhere else).

Connections are one-way. Each endpoint has at most one outgoing route; several
endpoints may lead to the same destination. A return route is a separate
connection and stays when the other is changed or deleted. The type only sets
the marker letter: travel works the same for every type.

## Session state

Besides the designed visibility and availability, each endpoint has a current
session state, for example a secret staircase that has been found. The dialog
has two parts that save separately:

| Button | Saves |
|---|---|
| **Save configuration** | Name, label, type, position, designed visibility and availability, destination, return link, arrival policy, notes |
| **Update session state** | Current visibility and availability for this session ("Use authored setting" follows the design) |

Each part shows its own unsaved status, and saving one keeps your unsaved edits
in the other. A new endpoint must be saved before its session state can be set.
**Close** or Escape asks before discarding unsaved edits.

**Reset passage session states** returns all endpoints on the map to their
designed state. Fog resets do not touch passage session states.

## Inspecting a destination

**Inspect destination** opens the saved destination map in the admin portal
only. The players' screen, the fog and the active map do not change.

## Travel

Travel moves the whole party: every player screen of the campaign switches to
the destination map.

1. Show the source map to players and save the endpoint.
2. Press **Travel…**. The confirmation shows the destination, the arrival
   policy, the passage's current state and how much of the destination the
   arrival would reveal.
3. If the passage is secret, blocked or needs approval, tick the approval box
   ("I approve this trip" or "Allow this trip despite passage restrictions").
   The approval counts for this trip only; it does not discover or unblock the
   passage.
4. Press **Travel to <map>**. **Back to passage** (or Escape) returns to the
   dialog with your edits intact.

Arrival policies:

- **Preserve destination fog**: switch maps and keep the destination's fog as it
  is.
- **Reveal destination area**: also reveal the area at the destination
  endpoint. All earlier exploration on both maps stays. An endpoint placed on a
  wall cannot reveal; move it into the room. A large arrival (the leak warning,
  a map without walls, or an area of 50% or more of the image) needs an extra
  confirmation.

Travel uses the saved configuration and session state, not unsaved dialog
fields, and asks first if you have unsaved edits. It checks that nothing changed
since the preview (the active map, both endpoints, the destination's walls and
fog); otherwise preview again. Repeating the same travel request never travels
twice. Clicking a marker never travels.

## What players see

**Show map passage markers (viewer)** and **Show passage labels (viewer)** (per
map, on by default) draw the markers of discovered endpoints whose position is
in a revealed area, clipped to the fog, with their player labels. Secret and
admin-only endpoints never appear. Markers are part of the image; players
cannot click them and receive no destinations, names or notes.

On the DM map, secret endpoints are purple, admin-only endpoints grey, and
endpoints with a broken link have a red outline.

## Broken links

Deleting an endpoint or a map leaves the routes that pointed to it broken; they
are never rerouted. The campaign page's **Map passage connections** list and
the [readiness check](campaign-tools.md#readiness-check) show broken links.
Replacing a map image does not move endpoints; reposition them if needed.

Passage endpoints are stored in the database, not in wall files or UVTT
exports. Campaign backups include them.
