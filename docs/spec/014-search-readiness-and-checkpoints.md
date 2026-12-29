# SPEC-014: Search, readiness check and session checkpoints

Campaign tools for the DM and superadmins, on the campaign page and in the
header of every campaign page in the admin portal.

## Behaviour

- **Search campaign** (or Ctrl+K / ⌘+K outside a field) searches map names, room
  names and notes, passage names, player labels and DM notes, and the imported
  note library. Every word must appear (case-insensitive, no wildcards); exact
  and prefix title matches first; at most 50 results; queries up to 200
  characters. Arrow keys and Enter open a result; **Open full search page**
  does the same without the dialog. A result opens a read-only **DM inspection**
  page highlighting the room or passage. Search never changes anything.
- **Check campaign** groups findings into errors, warnings and information: map
  images (present, inside storage, decodable, correct size), maps without walls,
  passage endpoints outside the image or on a wall pixel, missing or wrong
  destinations, notes whose room no longer matches the walls, the blank screen
  background, the Scrying Glass connection (failed check or expired token), and
  whether the campaign fits within the backup restore limits. Each finding links
  to a read-only **Inspect map (DM only)** page. The check never repairs anything.
- **Session checkpoints** save the campaign's play state under a name with
  optional notes: the active map (or blank), the parties and their settings,
  every map's fog history (with each step's party) and last-shown fog, door and
  portal entry states, passage session states and double-reveal appearances. Not
  the maps, walls, notes or settings.
- Restoring shows a comparison with the current state, needs the campaign name
  typed, and first saves an automatic safety checkpoint; player screens update
  at once. It only works while the maps have the same images, walls, alignment,
  boundary settings and passage design (names, notes and colours do not
  matter); no forced restore; a preview expires when the state changes.
- **Paired Scrying Glass checkpoints** (Read and write token): saving can also
  save a Scrying Glass checkpoint of the linked campaign's working encounter
  (ticked by default; only when it is the active campaign there), marked
  **+ Scrying Glass**. Restoring can also restore the pair (if unchanged since
  the preview). Each side reports separately and is not rolled back if the other
  fails. Safety checkpoints are never paired.
- The list shows 50 checkpoints per page; delete one by typing its name.
  Checkpoints are stored in the database and are not in campaign backups.

## Limits

- Search: 50 results, 200-character queries. Checkpoints: up to 64 MiB each.

## Sources

- [Campaign tools](../../wiki/user/campaign-tools.md) (Search, Readiness check, Session checkpoints)
