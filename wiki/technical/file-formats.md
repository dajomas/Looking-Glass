# File formats

## Wall sources

Uploaded wall files are detected by content. See [Walls](../user/walls.md#supported-wall-files)
for the list of supported sources. Parsing rules:

- **Foundry scene JSON.** Walls come from `walls[]` (`c` = `[x1, y1, x2, y2]`,
  `door`, `ds`, `move`, `sense`/`sight`). Alignment is computed from `width`,
  `height`, `padding`, `grid` and `background.offsetX/Y`:

  ```text
  offset = ceil(width × padding / grid) × grid + background.offsetX   (same for Y)
  scale  = image_width / scene_width                                 (same for Y)
  ```

  Both the v9 (`move` 0/1, `sense` 0/1/2) and the v10+ (0/10/20/30/40) value
  schemes are read.
- **Foundry adventures and compendiums.** Every non-empty entry of `scenes[]`
  is a wall set.
- **NeDB `.db` files.** Newline-delimited documents are replayed in order: a
  document with an `_id` replaces the earlier one with the same id, a record with
  a truthy `$$deleted` removes it, and anonymous documents are kept. Ids are
  case-sensitive strings.
- **Universal VTT** (`.dd2vtt`, `.uvtt`, `.df2vtt`). `line_of_sight` and
  `objects_line_of_sight` polylines become walls and `portals` doors,
  scaled by `resolution.pixels_per_grid` and `map_origin`. A base64 `image` is
  available as pack artwork.
- **ZIP packs.** Each supported entry is parsed separately; unsupported JSON is
  skipped and a bad entry does not block the others. Image references are
  resolved inside the ZIP (full path or path relative to the scene file,
  case-sensitive). Limits: 2,000 entries, 150 MiB unpacked; nested archives,
  absolute paths, traversal and duplicate paths are rejected.

Numbers must be finite; sizes, grid sizes and pixels-per-grid must be positive.
External URLs and file paths are never fetched. Foundry LevelDB directories are
not supported.

## UVTT export

The wall editor exports UVTT format 0.2:

- `resolution` with `map_origin` 0, `map_size` and `pixels_per_grid` (chosen
  at export, default 70); coordinates are image pixels divided by pixels per
  grid,
- `line_of_sight`, `objects_line_of_sight` and `portals` as the standard
  fallback,
- `image` (base64 PNG) when the map image is included,
- an extension object `looking_glass`.

| Looking Glass type | Standard field | Restored exactly through the extension |
|---|---|---|
| Wall | `line_of_sight` | Wall |
| Door, locked door, unlocked door | closed portal | Same type |
| Secret door | `line_of_sight` (not exposed as a door) | Secret door with discovered type |
| Window | `line_of_sight` | Window |
| Invisible | `objects_line_of_sight` | Invisible |
| Portal element | opaque boundary | Portal with complete pair configuration |
| Ethereal / non-blocking | omitted | Kept |

The extension (`version` 2 with portals, 1 without) holds the scene name and
every segment (`x1, y1, x2, y2, kind, blocks` plus passage configuration) in grid
units, and a SHA-256 checksum of the standard geometry and resolution. On
import:

- a file with a valid extension restores the exact types and portals,
- a file whose standard geometry was changed by another program (checksum
  mismatch) is rejected; remove the `looking_glass` field to import the
  standard geometry only,
- an unknown extension version is rejected,
- a file without the extension is read as ordinary UVTT.

Only the designed state is exported: never runtime locks, discoveries, fog or
passage endpoints between maps.

## Room-note Markdown

Imports take UTF-8 `.md`, `.markdown` or `.txt` files up to 1 MiB:

- The highest heading level that occurs (H1 before H2 …) separates rooms; ATX
  (`#`) and Setext (underlined) headings count. Headings inside code blocks,
  quotes or lists do not.
- The heading text, with inline formatting removed, is the room name (up to
  200 characters); the following content up to the next heading of that level
  is the note (up to 100,000 characters).
- At most 500 rooms per file. Text before the first room heading is ignored and
  reported. Reference-style link definitions must appear in each room's section.

**Export rooms** writes one `# Name` heading per named room, sorted by name, with
Markdown characters in names escaped, followed by the note unchanged.

## Campaign backup ZIP

| Entry | Content |
|---|---|
| `campaign.json` | Schema version, campaign name, description, active map, `background` flag and `scrying_glass_link` (origin, campaign ID and name of a Scrying Glass link, or `null`; never a token), `parties` (`null`, or the active party, the next party number, `shared_blank` and the party list, each party with its current `map`), and the campaign's rows from every portable table |
| `images/<map id>.png` | Map artwork |
| `alternate/<map id>.png` | Alternate artwork for double reveal |
| `background.png` | The blank screen background, present exactly when `campaign.background` is `true` |

Portable tables cover maps, walls, wall types, wall sources (raw bytes in
base64), fog operations (with eraser strokes) and snapshots, free-hand areas, runtime door and passage states, map
passages, room notes, the imported library, retained notes and double-reveal
data. Accounts, sessions, viewer assignments, checkpoints and travel records are
never included; author references are cleared. Restoring replaces the target
campaign's background with the backup's, or removes it when the backup has
none.

Restore accepts only the exact set of expected entries, allow-listed tables
and exact column sets, and checks identities and references. The one exception
is three unused `maps` columns that databases created by early versions still
carry (`disabled_wall_types`, `viewer_center_enabled`, `viewer_fit_enabled`):
backups never include them, restore ignores them in older backups and fills
them in on databases that have them. A wall-type setting that only exists in
`disabled_wall_types` is carried as a wall-type settings row. A failed
inspection or restore names the reason, for a column mismatch the table and
columns. No SQL from the
archive is executed and no path from the archive is extracted. Ids, file names
and passage destinations are remapped. Backups of the current schema are
accepted, as are backups from schema steps 15 to 26, which are converted while
reading (before step 19 they never carry a background, and restoring one removes the
target's background; before step 20 they carry no Scrying Glass link; before
step 23 their maps restore with labyrinth mode off; before step 24 the campaign
restores as one party and every fog step is for everyone; before step 25 every
party is on the shared screen's map; before step 27 a map has no free-hand areas and no
strokes). Backups hold no scribe steps (in the fog
history or the last-shown fog), because players are not part of a backup.
