# Room notes

Rooms (areas) can have a name and DM notes written in Markdown. Notes are for
the DM only: they never reach the player portal, the player image or the live
updates.

The **Room notes** panel is on the right of the fog editor. **Room notes ▸**
collapses or expands it (remembered in the browser). On narrow screens it sits
below the map.

## Selecting a room

- Tick **Select room (fog unchanged)** and click any room, revealed or hidden.
  In this mode clicks only select; fog, doors and passages are not affected.
- In normal Reveal mode, revealing a room also shows its notes, and clicking an
  already revealed room shows its notes without a fog action. When several
  named rooms are revealed at once, the first new one in alphabetical order is
  shown.

A selected room opens in read mode: its name and rendered notes, with an
**Edit room** button. An unnamed room picked in selection mode opens the editor
directly (its existing notes are kept).

## Editing

**Edit room** shows the editor:

- **Room name** (up to 200 characters, optional; a room without a name shows as
  "Unnamed room") and **notes** (Markdown, up to 100,000 characters).
- A toolbar for bold, italic, strikethrough, headings, bullet and numbered
  lists, quotes, inline code, code blocks, links and horizontal rules.
- **Paste Markdown** inserts clipboard text as Markdown source (Ctrl+V or ⌘+V in
  the notes field does the same).
- **Use imported room notes** (see below).
- **Clear name and notes** empties both fields in the draft.
- **Save room** saves and returns to read mode; **Cancel** discards the draft.

While editing, the room is marked on the DM map with an amber tint, outline and
an "Editing room notes" label. Leaving the page or selecting another room with
unsaved changes asks first. If someone else saved the same room in the
meantime, your save is refused; copy your text, reselect the room and try
again.

Rendered notes support headings, emphasis, lists, links, quotes, code, tables
and strikethrough. HTML is shown as text and images are not loaded.

Fog Undo and Reset never change notes.

## Named and unnamed areas

With **Select room** ticked, **Show named / unnamed areas** tints the areas of
the map, hidden ones included:

| Colour | Area |
|---|---|
| Grey | Cleared in Scrying Glass (see [Cleared rooms](#cleared-rooms-and-encounter-history)) |
| Blue | Named, with a matching battle setup in Scrying Glass |
| Green | Named, no battle setup found |
| Red | Unnamed |

A legend in the top-left corner gives the counts, for example
"Blue: battle setup (2) · Grey: cleared (1) · Green: named (4) · Red: unnamed (3)".
Grey wins over blue. Blue is only used
when the [Scrying Glass lookup](#scrying-glass-setup-lookup) is configured and
answers; setups match room names the same way as in **List rooms**. If the
lookup is configured but fails, named rooms stay green and the legend says
"Battle setups unavailable" with the reason. The overlay is visible to the DM
only and changes nothing, in Looking Glass or in Scrying Glass.

## How notes stay attached

A note belongs to the exact shape of its room. Wall changes elsewhere on the map
keep it attached. If a room's outline changes (walls, alignment, image size),
the name and notes are moved to **retained notes** instead of being lost or
attached to a different room.

**Retained notes** in the editor's top navigation opens a recovery page in a
new tab: choose a retained entry, read its full text and origin, click the
current room it belongs to (or type X/Y) and recover it. Recovery asks for
confirmation; replacing a room that already has notes needs an extra tick and
retains that room's text first. The retained entry stays available.

## Importing notes from Markdown

Open **Import room notes**, choose a UTF-8 `.md`, `.markdown` or `.txt` file and
press **Import notes**. The highest heading level present in the file becomes
the room names; everything up to the next heading of that level is the room's
notes. Lower headings stay inside the notes.

```markdown
## Entrance Hall
A cold breeze blows through the broken doors.

### Features
- Two cracked statues.

## Burial Chamber
Dust covers the stone coffins.
```

This creates "Entrance Hall" (including its Features section) and "Burial
Chamber". A single `# Title` above `## Room` headings would become one room
named after the title, so leave such a title out. Text before the first room
heading is ignored. See `docs/examples/room-notes.md` for a full example.

Limits: 1 MiB per file, 500 rooms per import, 200 characters per name, 100,000
characters per note. An invalid file is rejected as a whole.

Imported entries form a **library** for the map. They do not change any room by
themselves. Importing the same entry again does not duplicate it; changed text
adds a new entry.

### Assigning imported notes

In **Edit room**, choose an entry under **Use imported room notes**. The name
and notes fill the draft; review them and press **Save room**. If the draft
already has different unsaved text, you are asked before it is replaced.

The list only offers names that are not yet used by a room on this map
(case and surrounding spaces ignored). Renaming or clearing a room makes its
old name available again. When every name is used, the list says "All imported
room names are assigned".

### Managing the library

**List imported notes** shows every entry with its Markdown and status:
Unassigned, assigned with matching notes, or assigned with notes that were
edited afterwards.

- **Delete imported entry** (unassigned entries only) removes the entry. Rooms
  and notes are not affected. There is no undo.
- **Unassign from rooms** clears the name and notes (including later edits) of
  every room on this map with that name, so the name can be assigned again.
  There is no undo.

## Listing and exporting rooms

At the top of the panel:

- **List rooms** shows every named room on the map, sorted by name, whether it
  has notes, and whether a matching battle setup exists in Scrying Glass (when
  that lookup is configured; see below), with "cleared" for cleared rooms.
  **Refresh list** checks again.
- **Export rooms** downloads `<map name>-rooms.md` with one level-1 heading per
  named room and its notes. The file can be imported again. Use level-2 or lower
  headings inside notes, because level-1 headings would split rooms on import.
  For a campaign connected with a campaign token, **Include monsters and battles
  from Scrying Glass** (below **Export rooms**) adds, after each room's notes, its battle
  setups (a level-2 heading per setup and a table of its monsters; see
  [Monsters in the room panel](#monsters-in-the-room-panel)) and, for rooms
  that saw battles, an **Encounter history** section. Up to 100 setups are read
  per export. On a re-import these sections become part of the notes.

Unnamed areas are not listed or exported.

## Scrying Glass setup lookup

If the campaign is [connected to Scrying Glass](campaigns-and-maps.md#scrying-glass-connection),
or the server has a [server-wide Scrying Glass account](../technical/configuration.md#scrying_glass),
selecting a named room checks whether the Scrying Glass campaign has a battle
setup with the room's name. Matching setups appear in a green
panel, with an exact match labelled as such. A setup matches when its name is
the room name in slug form (lowercase, hyphens instead of spaces and symbols),
or that slug followed by a hyphen and a suffix: room "04 - Silent room" matches
setups `04-silent-room` and `04-silent-room-5-players`. A connected campaign
uses its linked Scrying Glass campaign, whatever either campaign is called;
otherwise the campaign is matched by its exact display name. The lookup only
reads; it never loads or changes a setup.

A battle setup in Scrying Glass has two names. Its **setup name** (for example
`04-silent-room`) identifies it and is the one rooms are matched against. Its
**display name** is the name as typed in Scrying Glass (for example "04 Silent
Room"). Looking Glass shows display names everywhere: the green panel (hover a
name to see its setup name), messages, List rooms, encounter history and the
export. Scrying Glass versions without display names show setup names. A setup
whose display name equals the room name, but whose setup name does not match,
is not a match. Renaming a setup in Scrying Glass to another spelling of the
same setup name changes only its display name; Looking Glass shows the new
display name within about a minute.

Changes in Scrying Glass show up by themselves. For a connected campaign, the
map editor follows the Scrying Glass campaign's change feed about every 15
seconds while it is open (and at once when its browser tab becomes visible
again). When a battle setup is created, renamed or deleted there, the selected
room's panel, **Show named / unnamed areas** (when on) and an open **List
rooms** window update within about 15 seconds. With the server-wide account,
which has no change feed, an answer is kept for up to a minute; select the
room again after that.

### Monsters in the room panel

For a campaign connected with a campaign token, each matching setup in the
green panel shows its monsters, read-only, two lines each: the name with HP
(current / max, temporary HP in brackets) on the right, then species, AC and
state (for example alive, defeated, captured or fled, plus "ally" and "in
battle"). Defeated monsters are dimmed. A
single setup opens its table; with several, open the one you want. Up to eight
setups per room are shown.

For the setup currently loaded in Scrying Glass the values are live: the panel
marks it "live (loaded in Scrying Glass)" and reads it again about every 15
seconds while the room stays selected. Other setups show their saved values. A
setup Scrying Glass cannot read says why, under its name. Nothing is shown with
the server-wide account, and the player portal never shows monsters.

### Cleared rooms and encounter history

For a campaign connected with a campaign token, selecting a named room also
shows the battles fought with its setups in Scrying Glass. A battle belongs to
the room when its setup's name, at the time or now, matches the room the same
way as the setup lookup.

- **Cleared:** when the room's latest battle ended *cleared* in Scrying Glass
  (at least one foe took part, and every foe still hostile at the end was
  defeated or captured; turned foes count as overcome), the panel shows
  **✓ Cleared**, the room turns grey in **Show named / unnamed areas**, and
  **List rooms** says "cleared". A later battle that does not end cleared
  removes the marker. Fled or remaining foes give "Ended, not cleared".
- **Remove cleared marker** hides the marker for that battle (for example after
  a respawn); **Show cleared marker** brings it back. A newer cleared battle
  marks the room again.
- **⚔ Battle in progress** shows while the room's latest battle is running.
- **Encounter history** lists the newest 20 battles: outcome, start and end
  time (in your browser's time zone), rounds and the foes defeated with their
  XP. "estimated" marks battles from before Scrying Glass recorded battles,
  reconstructed from its activity log. Only the newest 200 battles of the
  campaign are searched.

Markers and history follow Scrying Glass about every 15 seconds while the
editor is open. They are always read from Scrying Glass; only a removed marker
is stored in Looking Glass, and backups and campaign copies do not carry it.
DM only: nothing of this reaches the player portal.

### Creating a battle setup from a room

When the campaign is connected with a **Read and write** campaign token and no
setup matches the selected room, the panel offers **Create battle setup in
Scrying Glass**. It sends the room's name as you wrote it: Scrying Glass
creates an empty setup in the linked campaign with that display name and the
matching setup name (room "04 Silent Room" gives setup name `04-silent-room`),
then the panel shows the match with "Created battle setup 04 Silent Room in
Scrying Glass". A room that already matches a setup, including a suffixed one
such as `04-silent-room-reinforcements`, is not offered a second setup.
**List rooms** and **Show named / unnamed areas** show it as well (the overlay
refreshes at once when it is on).

Pressing it again, or creating a setup that already exists, changes nothing and
says "Battle setup … already exists". Creating a setup never changes Scrying
Glass's active campaign, the loaded setup, a running battle or the Client
Display; add the monsters in Scrying Glass. The button does not appear for a
read-only token or with the server-wide account, which only reads. A message
from Scrying Glass, such as a revoked token, is shown in the panel and on the
campaign page.

## Searching notes

[Search campaign](campaign-tools.md#search) finds text in room names, notes and
the imported library.
