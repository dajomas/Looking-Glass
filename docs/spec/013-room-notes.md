# SPEC-013: Room notes

Rooms (areas) can have a name and Markdown notes for the DM only. Notes never
reach the player portal, the player image or the live updates.

## Behaviour

- The **Room notes** panel is on the right of the fog editor (below the map on
  narrow screens); **Room notes ▸** folds it, remembered per browser.
- **Selecting:** **Select room (fog unchanged)** selects any room, revealed or
  hidden, without touching fog, doors or passages. In Reveal mode a reveal shows
  the room's notes (the first new named room alphabetically when several are
  revealed), and clicking a revealed room shows them without a fog action.
- A room opens in read mode (name, rendered notes, **Edit room**); an unnamed
  room picked in selection mode opens the editor.
- **Editing:** name (optional, up to 200 characters; else "Unnamed room") and
  Markdown notes (up to 100,000 characters), a formatting toolbar, **Paste
  Markdown**, **Use imported room notes**, **Clear name and notes**, **Save
  room**, **Cancel**. The room is marked amber on the DM map while edited;
  leaving with unsaved changes asks; a save over someone else's newer save is
  refused.
- Rendered notes support headings, emphasis, lists, links, quotes, code, tables
  and strikethrough; HTML shows as text and images are not loaded. Fog Undo and
  Reset never change notes.
- **Show named / unnamed areas** (with Select room) tints all areas for the DM:
  blue battle setup, grey cleared, green named, red unnamed, with a legend of
  counts; blue and grey need the Scrying Glass lookup.
- **Attachment:** a note belongs to the exact shape of its room. If the outline
  changes (walls, alignment, image size), name and notes move to **retained
  notes**, recoverable onto a current room (with confirmation; replacing a room's
  notes retains them first).
- **Import from Markdown** (UTF-8 `.md`, `.markdown`, `.txt`): the highest
  heading level present names the rooms; text up to the next such heading is
  the notes. Entries form a per-map **library** that changes no room by itself;
  identical entries are not duplicated. **Use imported room notes** fills the
  draft from an entry whose name is not yet used on the map. **List imported
  notes** shows status; **Delete imported entry** (unassigned) and **Unassign
  from rooms** have no undo.
- **List rooms** (named rooms, notes, matching battle setups, "cleared") and
  **Export rooms** (`<map name>-rooms.md`, one level-1 heading per named room,
  re-importable; optionally with Scrying Glass monsters, battle setups and
  encounter history for a token-connected campaign, up to 100 setups). Unnamed
  areas are not listed or exported.
- Scrying Glass setup lookup, monsters, cleared rooms, encounter history and
  creating a battle setup from a room: [SPEC-016](016-scrying-glass.md).

## Limits

- Name 200 characters, notes 100,000 characters.
- Import: 1 MiB per file, 500 rooms per import; an invalid file is rejected whole.

## Sources

- [Room notes](../../wiki/user/room-notes.md)
- [File formats: Room-note Markdown](../../wiki/technical/file-formats.md#room-note-markdown)
- [docs/room-list-and-export.md](../room-list-and-export.md), [docs/room-note-recovery.md](../room-note-recovery.md)
