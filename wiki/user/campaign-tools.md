# Campaign tools

These tools are available to a campaign's DM and to superadmins. They appear on
the campaign page and in the header of every campaign page in the admin portal.

## Search

**Search campaign**, or **Ctrl+K** / **⌘+K** when you are not typing in a field,
opens a search dialog for the current campaign. It searches:

- map names,
- room names and saved notes,
- passage names, player labels and DM notes,
- imported room-note library entries.

Every word of the query must appear (case-insensitive, no wildcards). Exact and
prefix title matches come first. At most 50 results are shown; queries are
limited to 200 characters. Use the arrow keys and Enter to open a result, Escape
to close. **Open full search page** offers the same search without the dialog.

A result opens a read-only **DM inspection** page that shows the stored text
and highlights the room or passage position on the map. Search and inspection
never change the player screen, the fog or anything else. Unsaved editor drafts
stay in their tab, but following a result leaves the current page.

## Readiness check

**Check campaign** runs a check of the whole campaign on request and groups the
findings into errors, warnings and information:

- map images: file present, inside storage, fully decodable, stored size
  correct,
- maps without walls (informational),
- passage endpoints outside the image or on a wall pixel, missing destinations,
  destinations in another campaign, links to the same map,
- room notes whose room no longer matches the current walls,
- the blank screen background, if set: file present, inside storage and
  decodable,
- the [Scrying Glass connection](campaigns-and-maps.md#scrying-glass-connection),
  if any: a failed last check or an expired token,
- whether the campaign fits within the backup restore limits.

Each finding links to **Inspect map (DM only)**, a read-only page that highlights
the reported point. **Run checks again** after fixing things. The check never
repairs or changes anything.

## Session checkpoints

**Session checkpoints** save the play state of the whole campaign under a name,
for example "Before session 12", with optional notes. A checkpoint holds:

- the active map (or the blank screen),
- the parties of a split party, the active party and their settings,
- every map's fog history (with each step's party) and last-shown fog,
- door lock and discovery states and portal entry states,
- passage session states,
- double-reveal appearances.

It does not hold the maps, walls, notes or settings themselves. Save editor
drafts first; a checkpoint records what is stored on the server.

To restore, open a checkpoint, review the comparison with the current state, type
the campaign name and press **Save safety checkpoint and restore**. The current
state is first saved as an automatic safety checkpoint, so you can go back.
Connected player screens update straight away.

A checkpoint can only be restored while the campaign has the same maps with the
same images, walls, alignment, boundary settings and passage design. Renaming
maps or rooms, editing notes and changing colours do not matter. There is no
forced restore. A preview expires when the state changes; reload it.

### Paired Scrying Glass checkpoints

When the campaign is [connected to Scrying Glass](campaigns-and-maps.md#scrying-glass-connection)
with a **Read and write** campaign token, saving offers **Also save a Scrying
Glass checkpoint of …** (ticked by default). Looking Glass then also asks
Scrying Glass to save a checkpoint of the linked campaign's working encounter,
named and annotated like the session checkpoint. The list marks such
checkpoints **+ Scrying Glass** with the setup that was loaded.

- Scrying Glass only saves checkpoints of its active campaign. When the linked
  campaign is not active there, the session checkpoint is still saved and the
  page says that the Scrying Glass checkpoint was not.
- Opening a paired checkpoint shows Scrying Glass's own preview (setup,
  monsters, combatants) and offers **Also restore the paired Scrying Glass
  checkpoint** (ticked). The typed campaign name confirms both. Looking Glass
  restores first; then Scrying Glass restores its checkpoint, if it has not
  changed since the preview.
- Each side reports on its own: if one side fails, the page says what was and
  was not saved or restored, and the other side is not rolled back.
- Scrying Glass keeps its 50 newest checkpoints, including one at every battle
  start, so an older paired checkpoint can disappear there; the preview then
  says so and only the Looking Glass side can be restored.
- The automatic safety checkpoint is never paired. Opening a checkpoint
  without a pair says so: restoring it changes Looking Glass only.

The list shows 50 checkpoints per page, including safety checkpoints. Delete a
checkpoint by typing its name. Checkpoints are stored in the database (up to
64 MiB each) and are not included in campaign backups.

## Backup and restore

Under **Settings → Backup / Restore** on the campaign page:

1. **Download campaign backup** saves a ZIP of the campaign: name, description,
   blank screen background, all maps with artwork and alternate artwork, alignment, walls, door and
   portal design and state, fog history, passages, room notes, retained notes,
   the imported library, wall sources and double-reveal state.
2. To restore, choose a ZIP and press **Inspect campaign backup**. Nothing
   changes yet. The preview shows the source campaign, maps, contents and sizes,
   or names why the file cannot be restored (for example "Backup columns do not
   match this version" or "the file is not a valid ZIP archive"). The server log
   records the same reason with details.
3. Select the same ZIP again, type the current campaign name and press **Save
   recovery backup and restore**.

Restoring replaces all content of this campaign with the backup. The owner and
the assigned players stay. Before replacing anything, the server saves a
**recovery backup** of the current content; download it from the success page
or from **Retained recovery backups**, and restore it like any backup to go
back. If the recovery backup cannot be made, the restore does not happen.

A backup from another campaign can be restored into this one. A preview expires
after 15 minutes, on a server restart, or when the campaign changes. Backups
and their unpacked contents are limited by the upload limit (150 MB by
default). Session checkpoints are not part of a backup, and older checkpoints
usually cannot be restored after a backup restore.

Keep backups private: they contain the whole map and all DM notes, and they are
not encrypted. A campaign backup does not replace a backup of the whole
installation ([Operations](../technical/operations.md#backups)).

### Restore as a new campaign

On the **Campaigns** page, **Restore a backup as a new campaign** creates a new
campaign from a backup ZIP; no existing campaign changes, so there is no
preview or confirmation. Choose the ZIP, optionally type a name, and press
**Restore as new campaign**.

- Without a name the campaign gets the name from the backup; if a campaign
  with that name exists, " (restored)" is added.
- You become the owner. Players, viewers and a Scrying Glass token are not in a
  backup: add viewers and connect Scrying Glass afterwards. The new campaign is
  not shown to anyone until you show a map.
- If the backup cannot be restored, the page names the reason and no campaign
  is created.
- Any admin or superadmin can do this, like creating a campaign. Uploads
  through a reverse proxy need its upload limit raised (see
  [Deployment](../technical/deployment.md)).

## Duplication

See [Campaigns and maps](campaigns-and-maps.md#copying-maps-and-campaigns).
