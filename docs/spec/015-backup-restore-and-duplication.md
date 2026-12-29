# SPEC-015: Backup, restore and duplication

A campaign can be saved as a ZIP, restored into an existing campaign or as a
new one, and copied within the server.

## Behaviour

- **Download campaign backup** (Settings → Backup / Restore): a ZIP with name,
  description, blank screen background, all maps with artwork and alternate
  artwork, alignment, walls, door and portal design and state, fog history,
  passages, room notes, retained notes, the imported library, wall sources,
  double-reveal state, free-hand areas and strokes, and parties.
- **Restore** in two steps: **Inspect campaign backup** previews the source,
  maps, contents and sizes or names why the file cannot be restored (also in the
  server log); then the same ZIP again, the campaign name typed, **Save recovery
  backup and restore**.
- Restoring replaces all content of the campaign; owner and players stay. A
  **recovery backup** of the current content is saved first (no restore without
  it), downloadable from the result page or **Retained recovery backups**.
- A backup from another campaign can be restored. A preview expires after 15
  minutes, on a restart, or when the campaign changes. Older backups (earlier
  schema steps) still restore.
- **Restore as a new campaign** (Campaigns page) creates a campaign from a ZIP
  without touching any other: the backup's name (plus " (restored)" if taken) or
  a typed one; the restorer owns it; no viewers or Scrying Glass token; shown to
  no one until a map is shown. Any admin or superadmin can do it.
- Not in a backup: session checkpoints, viewers and party membership, the
  Scrying Glass token, removed cleared markers. Older checkpoints usually cannot
  be restored after a backup restore.
- Backups are not encrypted and contain the whole map and all DM notes: keep
  them private. They do not replace a backup of the whole installation.
- **Duplication** (map or campaign): see [SPEC-002](002-campaigns-and-maps.md).

## Limits

- Backups and their unpacked contents within the upload limit (150 MB by default).

## Sources

- [Campaign tools: Backup and restore](../../wiki/user/campaign-tools.md#backup-and-restore)
- [File formats: Campaign backup ZIP](../../wiki/technical/file-formats.md#campaign-backup-zip)
- [docs/campaign-backup.md](../campaign-backup.md), [docs/room-note-backup.md](../room-note-backup.md)
