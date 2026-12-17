# I15: Scrying Glass setup display names, version 2.9.0 (2026-12-17)

## Request

Scrying Glass (SG-TODO-046) now keeps a battle setup's typed name as
`display_name` beside the setup name (`name`, the unchanged slug identifier).
The user passed on Scrying Glass's change description. The request was to
match on setup names only, show display names with a fallback to `name`, and
have create-from-room send the room's own name. The summary is recorded in
`docs/todo/024-scrying-glass-integration-api-2026-12-15.md` ("Display names").

## Conflict check (before building)

None found:

- `scrying_glass.setup_slug` already is Scrying Glass's rule (80 characters,
  no trailing `-`).
- `scrying_glass_matches.expand_matches` already matches the slug or the slug
  plus `-` and a non-empty suffix. `can_create` already requires that nothing
  matches that way.
- Looking Glass stores no setup links. Cleared dismissals are keyed by the
  room slug. A checkpoint pair keeps the checkpoint answer's `setup`, a setup
  name; Scrying Glass's checkpoint answers have no display name, so the
  checkpoint list still shows the setup name.
- A room name without letters or digits is refused by Looking Glass before
  asking Scrying Glass (400 with Looking Glass's text). A 422 from Scrying
  Glass would be shown with its own message (`_error_body`).

## How

- `scrying_glass_connection`:
  - `SetupNames` is a list of setup names with `display_names` (only where they
    differ); `display_text` collapses whitespace and limits to 100 characters.
  - `parse_setups` returns `SetupNames`. `catalog` adds
    `setup_display_names` to the synthesized campaign, the same key as the
    session lookup.
  - `create_setup` returns `(created, name, display)`. `parse_monsters` keeps
    `display_name` (from `setup_display_name`).
- `scrying_glass_history.parse_battles` adds `setup_display` (from
  `current_setup_display_name`).
- `scrying_glass_matches.expand_matches` adds `setup_display_names` for the
  matched names only, validated, and only when non-empty. The one-match
  message uses the display name.
- `room_overview.with_setups` passes `setup_display_names` per room. The
  export uses the display name for monster headings, and `battle_line` adds
  "setup …".
- Create route: sends `" ".join(room_name.split())`. The response adds
  `display_name` and messages use it. The mismatch warning still compares
  setup names.
- UI:
  - The panel list shows the display name in `span.scrying-setup-name` with
    `title="Setup name: …"`.
  - List rooms shows the display name.
  - History details start with "Setup: …".
  - Asset versions are `scrying-display-1`.
- Caching is unchanged: display names come from the latest campaign answer
  (60 s catalog cache, change feed).

## Tests

- `test_scrying_glass_connection.py`:
  - Matching ignores display names: a setup `04-silent-room` with display name
    "Silent Room (old wing)" still matches room "04 Silent Room", and a setup
    displayed as "04 Silent Room" with another setup name does not.
  - Messages use display names. Older Scrying Glass without display names, and
    the session lookup with and without `setup_display_names` (bad entries
    ignored), still work.
  - Create sends the room's own name and handles 201/200, a missing
    `display_name` and a 422 message.
  - The monster display name is kept.
- `test_scrying_glass_history.py`: `setup_display` and the export line with its
  fallback.
- `test_room_overview_monsters.py`: the export heading uses the display name.
- `test_scrying_glass_connection_web.py`:
  - Create sends "04 Silent Room" and shows the display name; an existing setup
    is shown with its own display name.
  - A `-reinforcements` setup counts as having a setup (no create offer).
  - Display names appear in `/check` and the room list.
- JS: panel labels and tooltips, the exact-match label, history "Setup:", and
  the List rooms column.

## Status

Built in 2.9.0 (CI run 49989325397 green). The user's first live test ran
2.8.1. That build sent the converted name, so new setups got the slug as
display name, and it showed setup names. On 2.9.0 both work: create from
room gives the typed room name as display name, and rooms with a setup show
its display name. Accepted 2026-12-17. I15 closed.
