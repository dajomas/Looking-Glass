# I10: monsters in the room panel, version 2.6.0 (2026-12-16)

## What

For a campaign connected with a campaign token (I14):

- **Room panel:** the matching setups of a selected named room show their
  monsters read-only (name, species, AC, HP / max HP with temporary HP, and
  state with ally and in-battle), up to eight setups.
- **Live setup:** the setup loaded in Scrying Glass is marked live and read
  again about every 15 s while the room stays selected.
- **Export with monsters:** the room export can include a monster table per
  setup.
- **DM only:** all of this is admin routes only; the viewer never sees
  monsters.

## How

- Client (`services/scrying_glass_connection.py`):
  - `parse_monsters` keeps only the display fields. Text is trimmed and at
    most 200 characters (state 40). A number of the wrong type becomes None. A
    missing state is derived from `defeated`. At most 2,000 monsters; more
    sets `truncated`.
  - `setup_monsters(token, sg_id, setup)` requests
    `GET .../campaigns/{id}/setups/{name}/monsters` (both URL-quoted).
  - `MonsterCache`/`monsters`: per (campaign, token, Scrying Glass campaign,
    setup). It keeps live setups 15 s, saved ones 60 s and failures 15 s, with
    at most 256 entries. It fetches outside its lock.
  - `monsters_for(...)` returns one entry per setup, `{name, live, truncated,
    monsters}` or `{name, error}`.
  - `forget_campaign` clears both the setup and the monster cache. It is used
    by the change feed, connect, test, disconnect and create.
- Routes:
  - `POST /api/maps/{map}/scrying-glass/monsters` (CSRF) takes the room
    re-check (`_room_name`) and the setups from the same lookup as `/check`. It
    returns `{enabled, setups, more, refresh_seconds}` (`refresh_seconds` 15
    when a setup is live). Without a campaign token it returns
    `enabled: false`.
  - `POST /api/maps/{map}/room-export.md` (form CSRF) exports with
    `room_overview.monster_tables` after each room's notes: one level-2
    heading per setup, cells escaped, at most 100 setups read. It refuses (400)
    without a campaign token or when Scrying Glass cannot list setups. The GET
    export is unchanged.
- UI:
  - `LGScryingGlassRoom` loads monsters after a matched check (fresh or cached)
    and renders a `<details>` table per setup into the setup's list item
    (`.scrying-monsters`), using text nodes only. It is open when there is one
    setup; defeated rows get `.scrying-defeated`; errors show per setup.
    `more` gives a note. Live data is re-read on a timer that stops when the
    room changes (four times slower in a hidden tab).
  - `map_editor.html`, when `sg_follow` is set, has an "Export with monsters
    from Scrying Glass" checkbox and a hidden POST form;
    `room_overview.js` submits it instead of following the link when the box
    is ticked.
  - Asset versions are `scrying-monsters-1`.

## Tests

- `test_scrying_glass_connection.py`: parsing, URL, cache TTLs, errors and
  forget, `monsters_for`, `forget_campaign`.
- `test_room_overview_monsters.py`: the export Markdown.
- `test_scrying_glass_connection_web.py`: `/monsters` (CSRF, setups, live
  refresh, caching, stale revision, not connected) and the export with
  monsters (page controls, GET unchanged, CSRF, content, refusal without a
  token).
- `test_scrying_glass_room.js`: the tables, live re-read, timers of an old
  room, per-setup and request errors, a single setup open, nothing without the
  monster API.

## Layout fix (2.6.1)

The first live look (user screenshots) showed the five-column table cramped
in the room panel: AC and HP split mid-word and struck-through rows were hard
to read. `monsterTable` now renders `ul.scrying-monster-list` with two lines
per monster: `.scrying-monster-top` (name, `HP …` without wrapping) and
`.scrying-monster-info` (species · AC · state). Defeated rows are dimmed
(`li.scrying-defeated`, opacity), not struck through. The match list may grow
to 24rem before it scrolls. Asset versions are `scrying-monsters-2`. The
layout was checked in a 300 px panel with long names, temporary HP and
defeated monsters. CI for 2.6.0: run 49886906519 green; e2e
20261216T193009Z 60/60.

The user confirmed the 2.6.1 layout looks much better. One remaining detail
in the screenshots: with a scrolling list the scrollbar covered the end of
"HP 1/1". 2.6.2 adds right padding and `scrollbar-gutter: stable` to
`.scrying-match-list` (CSS `scrying-monsters-3`).

## Status

Built in 2.6.0, layout in 2.6.1 and 2.6.2 (CI run 49889905402 green).
Accepted by the user on 2026-12-16:

- **Layout:** the 2.6.2 layout looks fine.
- **Live updates:** HP changed by hand in Scrying Glass, and damage dealt in
  a battle, showed up in the panel by themselves.
- **Export:** the export with monsters contains the monster tables.

I10 closed.
